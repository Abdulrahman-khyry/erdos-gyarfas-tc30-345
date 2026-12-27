import sys, os, json, time, itertools, threading, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'gadget_hunt_20261226'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'open_points_20261226'))
from common import *
from options import gadget_options
from cp_assign import cycle_slots
try:
    from pysat.solvers import Cadical195
    from pysat.card import CardEnc, EncType
except ImportError:
    Cadical195 = CardEnc = EncType = None
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
GADGETS = json.load(open(os.path.join(HERE, '..', 'gadget_hunt_20261226', 'devine_library.json')))
for g in GADGETS:
    g['edges'] = [tuple(e) for e in g['edges']]
KEEP = ['K1-singleton', 'K3', 'M7', 'B8', 'Q15']
SHORT = {'K1-singleton': 'K1', 'K3': 'K3', 'M7': 'M7', 'B8': 'B8', 'Q15': 'Q15'}
PIECES = [('K1', 1, 0), ('K3', 3, 3), ('M7', 7, 7), ('B8', 8, 8), ('Q15', 15, 11)]
OPTS_ALL = gadget_options(GADGETS)
OPTS = [o for o in OPTS_ALL if o['source'] in KEEP]
for o in OPTS:
    o['short'] = SHORT[o['source']]

def tutte_coxeter():
    duads = list(itertools.combinations(range(6), 2)); synthemes = []
    def gen(rem, cur):
        if not rem: synthemes.append(tuple(sorted(cur))); return
        a = min(rem)
        for b in rem:
            if b > a: gen(rem - {a, b}, cur + [(a, b)])
    gen(set(range(6)), [])
    edges = [(i, 15 + j) for i, d in enumerate(duads)
             for j, s in enumerate(synthemes) if d in s]
    return 30, sorted(edges)

def mcgee():
    e = set()
    for i in range(24):
        e.add(tuple(sorted((i, (i + 1) % 24))))
        d = [12, 7, -7][i % 3]
        e.add(tuple(sorted((i, (i + d) % 24))))
    return 24, sorted(e)

def girth(n, e):
    a = adj(n, e); best = 99
    for s in range(n):
        dist = {s: 0}; par = {s: -1}; q = [s]
        for v in q:
            for w in a[v]:
                if w not in dist:
                    dist[w] = dist[v] + 1; par[w] = v; q.append(w)
                elif par[v] != w and par[w] != v:
                    best = min(best, dist[v] + dist[w] + 1)
    return best

def random_cubic_girth(n, gmin, rng, tries=200000):
    for t in range(tries):
        stubs = [v for v in range(n) for _ in range(3)]
        rng.shuffle(stubs)
        edges = set(); ok = True
        for i in range(0, len(stubs), 2):
            u, v = stubs[i], stubs[i + 1]
            if u == v or tuple(sorted((u, v))) in edges: ok = False; break
            edges.add(tuple(sorted((u, v))))
        if not ok: continue
        e = sorted(edges)
        a = adj(n, e); seen = {0}; stack = [0]
        while stack:
            x = stack.pop()
            for w in a[x]:
                if w not in seen: seen.add(w); stack.append(w)
        if len(seen) != n: continue
        if girth(n, e) >= gmin:
            return e, t + 1
    return None, tries

def mixes_for(nslots, cap, mins_floor=None):
    out = []
    for a in range(nslots + 1):
     for b in range(nslots + 1 - a):
      for c in range(nslots + 1 - a - b):
       for d in range(nslots + 1 - a - b - c):
        e = nslots - a - b - c - d
        size = a + 3*b + 7*c + 8*d + 15*e
        mins = 3*b + 7*c + 8*d + 11*e
        if size <= cap and (mins_floor is None or mins >= mins_floor):
            out.append(dict(counts=dict(K1=a, K3=b, M7=c, B8=d, Q15=e),
                            size=size, mins=mins))
    return out

class Enc:
    def __init__(self):
        self.clauses = []; self.top = 0
    def new(self):
        self.top += 1; return self.top
    def add(self, cl): self.clauses.append(list(cl))
    def atleast(self, lits, bound):
        if bound <= 0: return
        if bound > len(lits): self.add([]); return
        cnf = CardEnc.atleast(lits=lits, bound=bound, top_id=self.top,
                              encoding=EncType.seqcounter)
        self.clauses += cnf.clauses; self.top = max(self.top, cnf.nv)
    def atmost(self, lits, bound):
        if bound >= len(lits): return
        if bound < 0: self.add([]); return
        cnf = CardEnc.atmost(lits=lits, bound=bound, top_id=self.top,
                             encoding=EncType.seqcounter)
        self.clauses += cnf.clauses; self.top = max(self.top, cnf.nv)
    def equals(self, lits, bound):
        self.atleast(lits, bound); self.atmost(lits, bound)

def dp_threshold(enc, slot_a, kmax):
    """slot_a[i][t-1] = [v_i>=t], v_i in 0..5. Returns d[0..kmax],
    d[k]=[sum v_i>=k] (d[0]=None meaning True)."""
    # prev[k] var or None(True)/False sentinel via special handling
    prev = [None] + [False] * kmax  # sum of 0 slots >=k>0 is False
    vmax = len(slot_a[0])
    for av in slot_a:
        cur = [None] + [enc.new() for _ in range(kmax)]
        for k in range(1, kmax + 1):
            # forward: (v>=t and prev>=k-t) -> cur>=k, t=0..5
            for t in range(0, vmax + 1):
                pk = prev[k - t] if k - t >= 0 else None
                if pk is False: continue
                cl = []
                if t >= 1: cl.append(-av[t - 1])
                if pk is not None: cl.append(-pk)
                cl.append(cur[k]); enc.add(cl)
            # backward: cur>=k and v==t -> prev>=k-t
            for t in range(0, vmax + 1):
                pk = prev[k - t] if k - t >= 0 else None
                if pk is None: continue  # prev>=<=0 always true
                cl = [-cur[k]]
                if t >= 1: cl.append(-av[t - 1])
                if t <= vmax - 1: cl.append(av[t])  # not(v>=t+1)
                if pk is not False: cl.append(pk)
                enc.add(cl)
            if k > 1: enc.add([-cur[k], cur[k - 1]])
        prev = cur
    return prev

def build(base_n, base_edges, mix, mode='alllong', slot0_type=None,
          surplus_cap=True, extra_cycles=None):
    """mode alllong: every quotient cycle L<=32 gets minsum>=33-L (only
    non-automatic ones encoded). Returns (enc, x) x[s]=list of option vars."""
    cycles = all_simple_cycles(base_n, base_edges)
    cyc = cycle_slots(base_n, base_edges, cycles)
    enc = Enc(); S = base_n; O = len(OPTS)
    x = [[enc.new() for _ in range(O)] for _ in range(S)]
    for s in range(S):
        enc.add(x[s])
        for i in range(O):
            for j in range(i + 1, O):
                enc.add([-x[s][i], -x[s][j]])
    # piece counts
    for name, cnt in mix['counts'].items():
        lits = [x[s][o] for s in range(S) for o in range(O) if OPTS[o]['short'] == name]
        enc.equals(lits, cnt)
    # threshold indicators a[s][pi][t], t=1..5 : pmin>=t
    a = [[[enc.new() for _ in range(5)] for _ in range(3)] for _ in range(S)]
    for s in range(S):
        for pi in range(3):
            for t in range(1, 6):
                av = a[s][pi][t - 1]
                for o in range(O):
                    if OPTS[o]['pmin'][pi] >= t: enc.add([-x[s][o], av])
                    else: enc.add([-x[s][o], -av])
    if slot0_type:
        reps = [o for o in range(O) if OPTS[o]['short'] == slot0_type]
        enc.add([x[0][reps[0]]])  # one orientation rep (arc-transitive bases)
    # allowed pmin floor per slot given mix types present
    present = [o for o in range(O) if mix['counts'][OPTS[o]['short']] > 0]
    pmin_floor = min(min(OPTS[o]['pmin']) for o in present)
    ncons = 0; surplus = None
    # surplus identity only when 90 8-cycles, each slot-pair on exactly 8
    inc8 = Counter()
    for L, slots in cyc:
        if L == 8:
            for s, pi in slots: inc8[(s, pi)] += 1
    if len([1 for L, _ in cyc if L == 8]) == 90 and set(inc8.values()) == {8} \
            and len(inc8) == 90:
        surplus = 8 * mix['mins'] - 2250
    cyc8 = [(L, slots) for L, slots in cyc if L == 8]
    excess_vars = []
    for L, slots in cyc:
        if L > 32: continue
        need = 33 - L
        if need <= L * pmin_floor: continue
        f = pmin_floor
        need_s = need - L * f
        kmax = need_s
        if surplus_cap and surplus is not None and L == 8 and surplus >= 0:
            kmax = need_s + min(15, surplus)
        d = dp_threshold(enc, [a[s][pi][f:] for s, pi in slots], kmax)
        enc.add([d[need_s]]); ncons += 1
        if surplus_cap and surplus is not None and L == 8 and surplus >= 0:
            for t in range(1, min(15, surplus) + 1):
                excess_vars.append(d[need_s + t])
    if excess_vars:
        enc.atmost(excess_vars, surplus)
    if extra_cycles:
        for L, slots in extra_cycles:
            need = 33 - L
            lits = [a[s][pi][t] for s, pi in slots for t in range(5)]
            enc.atleast(lits, need); ncons += 1
    return enc, x, dict(cycles=len(cycles), cycle_cons=ncons,
                        cyc8=len(cyc8), surplus=surplus)

def solve_enc(enc, x, time_limit=600):
    solver = Cadical195(bootstrap_with=enc.clauses)
    timer = threading.Timer(time_limit, solver.interrupt)
    t0 = time.time(); timer.start()
    try:
        res = solver.solve_limited(expect_interrupt=True)
    finally:
        timer.cancel()
    wall = time.time() - t0
    out = dict(status='SAT' if res else ('UNSAT' if res is False else 'UNKNOWN'),
               wall=round(wall, 2), vars=enc.top, clauses=len(enc.clauses))
    if res:
        model = set(solver.get_model())
        assign = []
        for s in range(len(x)):
            chosen = [o for o, v in enumerate(x[s]) if v in model]
            assert len(chosen) == 1, (s, chosen)
            assign.append(chosen[0])
        out['assign'] = assign
        out['sources'] = [OPTS[o]['short'] for o in assign]
        out['total_n'] = sum(OPTS[o]['size'] for o in assign)
    solver.delete()
    return out

def verify_full(base_n, base_edges, assign, label):
    """assign: indices into OPTS. Full oracle + assembled counts."""
    cycles = all_simple_cycles(base_n, base_edges)
    cyc = cycle_slots(base_n, base_edges, cycles)
    viol = []
    for L, slots in cyc:
        lo = L + sum(OPTS[assign[s]]['pmin'][pi] for s, pi in slots)
        hi = L + sum(OPTS[assign[s]]['pmax'][pi] for s, pi in slots)
        if any(lo <= T <= hi for T in (4, 8, 16, 32)):
            viol.append((L, lo, hi))
    assignment = [(OPTS[o]['gi'], tuple(OPTS[o]['perm'])) for o in assign]
    n, e = assemble(base_n, base_edges, assignment, GADGETS)
    a = adj(n, e); degs = [len(a[v]) for v in range(n)]
    counts = {L: cycle_count(n, e, L) for L in (4, 8, 16)}
    g6 = graph6(n, e)
    out = dict(label=label, n=n, m=len(e), mindeg=min(degs),
               degrees=sorted(Counter(degs).items()),
               counts={str(k): v for k, v in counts.items()},
               oracle_violations=len(viol), oracle_cycles=len(cycles),
               graph6=g6, sha256=sha(g6))
    print('VERIFY', json.dumps({k: v for k, v in out.items() if k != 'graph6'}), flush=True)
    return out

def run_mix(base_name, base_n, base_edges, mix, time_limit=600,
            slot0_cases=True, surplus_cap=True):
    types = [t for t, c in mix['counts'].items() if c > 0]
    cases = types if slot0_cases else [None]
    results = []
    for st in cases:
        enc, x, info = build(base_n, base_edges, mix, slot0_type=st,
                             surplus_cap=surplus_cap)
        r = solve_enc(enc, x, time_limit)
        r.update(info); r['slot0_type'] = st; r['mix'] = mix; r['base'] = base_name
        print(base_name, mix['counts'], 'size', mix['size'], 'slot0', st,
              r['status'], 'wall', r['wall'], 'vars', r['vars'],
              'clauses', r['clauses'], 'cyccons', info['cycle_cons'], flush=True)
        results.append(r)
        if r['status'] == 'SAT':
            r['verify'] = verify_full(base_n, base_edges, r['assign'],
                                      f"{base_name}_size{mix['size']}")
            return 'SAT', results
    if all(r['status'] == 'UNSAT' for r in results):
        return 'UNSAT', results
    return 'UNKNOWN', results

if __name__ == '__main__':
    print('opts', [(o['short'], o['perm'], o['pmin'], o['pmax']) for o in OPTS])
    bn, be = tutte_coxeter()
    cycles = all_simple_cycles(bn, be)
    print('TC30 girth', girth(bn, be), 'cycles', len(cycles),
          Counter(len(c) for c in cycles))
    # pair incidence on 8-cycles
    cyc = cycle_slots(bn, be, cycles)
    inc = Counter()
    for L, slots in cyc:
        if L == 8:
            for s, pi in slots: inc[(s, pi)] += 1
    print('8cyc pair incidence values', Counter(inc.values()), 'pairs', len(inc))

def tc30_aut_generators():
    """S6 action on duads(0-14)/synthemes(15-29). Returns list of
    (slot_perm, opt_transform) where opt_transform[s][o]=option index that
    assignment at s maps to at slot_perm[s]."""
    bn, be = tutte_coxeter()
    duads = list(itertools.combinations(range(6), 2))
    synthemes = []
    def gen(rem, cur):
        if not rem: synthemes.append(tuple(sorted(cur))); return
        a = min(rem)
        for b in rem:
            if b > a: gen(rem - {a, b}, cur + [(a, b)])
    gen(set(range(6)), [])
    didx = {d: i for i, d in enumerate(duads)}
    sidx = {s: 15 + i for i, s in enumerate(synthemes)}
    inc = {v: [] for v in range(bn)}
    for ei, (u, v) in enumerate(be):
        inc[u].append(ei); inc[v].append(ei)
    for v in inc: inc[v].sort()
    eidx = {tuple(sorted(e)): i for i, e in enumerate(be)}
    opt_by_key = {(o['short'], tuple(o['pmin']), tuple(o['pmax'])): i for i, o in enumerate(OPTS)}
    gens = []
    for p in [(1,0,2,3,4,5), (1,2,3,4,5,0)]:
        slot_perm = [None]*bn
        for i, d in enumerate(duads):
            slot_perm[i] = didx[tuple(sorted((p[d[0]], p[d[1]])))]
        for i, s in enumerate(synthemes):
            img = tuple(sorted(tuple(sorted((p[a], p[b]))) for a, b in s))
            slot_perm[15+i] = sidx[img]
        # edge perm
        edge_perm = [None]*len(be)
        for ei, (u, v) in enumerate(be):
            edge_perm[ei] = eidx[tuple(sorted((slot_perm[u], slot_perm[v])))]
        opt_tr = []
        for s in range(bn):
            sp = slot_perm[s]
            # k-th incident edge at s maps to k'-th at sp
            kmap = {}
            for k, ei in enumerate(inc[s]):
                kmap[inc[sp].index(edge_perm[ei])] = k
            row = []
            for o in OPTS:
                # pmin/pmax pattern of transformed option: pair pi at sp
                # corresponds to pair pi0 at s via incident-edge positions
                pairpos = {(0,1):0,(1,0):0,(0,2):1,(2,0):1,(1,2):2,(2,1):2}
                newpmin=[None]*3; newpmax=[None]*3
                for (i,j),pi in [((0,1),0),((0,2),1),((1,2),2)]:
                    # positions i,j at sp came from positions kmap[i],kmap[j] at s
                    pi0=pairpos[(kmap[i],kmap[j])]
                    newpmin[pi]=o['pmin'][pi0]; newpmax[pi]=o['pmax'][pi0]
                row.append(opt_by_key[(o['short'], tuple(newpmin), tuple(newpmax))])
            opt_tr.append(row)
        gens.append((slot_perm, opt_tr))
    return gens

def add_lex_leader(enc, x, gens):
    """v <=lex g(v) for each generator. v[s]=option index at s."""
    S = len(x); O = len(x[0])
    for slot_perm, opt_tr in gens:
        # gv[s] = transformed option index arriving at s: from s0=inv_perm[s]
        inv = [0]*S
        for s, sp in enumerate(slot_perm): inv[sp] = s
        # eq_prefix[s]: v[0..s-1]==gv[0..s-1]
        eq = enc.new(); enc.add([eq])
        for s in range(S):
            s0 = inv[s]
            # gt[s]: v[s] > gv[s]  forbidden under eq
            # v[s]=o, gv[s]=opt_tr[s0][o0]; forbid o>o' pairs under eq
            for o in range(O):
                for o0 in range(O):
                    if o > opt_tr[s0][o0]:
                        enc.add([-eq, -x[s][o], -x[s0][o0]])
            if s == S-1: break
            neq = enc.new()
            # neq -> eq and v[s]==gv[s]
            enc.add([-neq, eq])
            for o in range(O):
                # neq and v[s]=o -> gv[s]=o i.e. x[s0][o0] for opt_tr=o
                allowed = [o0 for o0 in range(O) if opt_tr[s0][o0] == o]
                enc.add([-neq, -x[s][o]] + [x[s0][o0] for o0 in allowed])
            eq = neq
