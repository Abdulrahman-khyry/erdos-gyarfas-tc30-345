import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from attack import OPTS, Enc, tutte_coxeter, verify_full
from common import all_simple_cycles
from cp_assign import cycle_slots
from pysat.solvers import Cadical195

BN, BE = tutte_coxeter()
_CYC = {}
def cycles_lmax(lmax):
    if lmax not in _CYC:
        cyc = cycle_slots(BN, BE, all_simple_cycles(BN, BE))
        _CYC[lmax] = [(L, slots) for L, slots in cyc if L <= lmax]
    return _CYC[lmax]

def weighted_dp(enc, items, kmax):
    """items: list of (var, weight). d[k]=[sum w_i*var_i >= k], k=1..kmax."""
    prev = [None] + [False] * kmax
    for var, w in items:
        cur = [None] + [enc.new() for _ in range(kmax)]
        for k in range(1, kmax + 1):
            pk = prev[k]
            pw = prev[k - w] if k - w >= 0 else None
            # forward: prev>=k -> cur ; var & prev>=k-w -> cur
            if pk is not None and pk is not False:
                enc.add([-pk, cur[k]])
            elif pk is None:
                enc.add([cur[k]])
            if pw is None:
                enc.add([-var, cur[k]])
            elif pw is not False:
                enc.add([-var, -pw, cur[k]])
            # backward: cur & !var -> prev>=k ; cur & var -> prev>=k-w
            if pk is False:
                enc.add([-cur[k], var])
            elif pk is not None:
                enc.add([-cur[k], var, pk])
            if pw is False:
                enc.add([-cur[k], -var])
            elif pw is not None:
                enc.add([-cur[k], -var, pw])
            if k > 1:
                enc.add([-cur[k], cur[k - 1]])
        prev = cur
    return prev

# pmin in {0,1,2,3,5}: minsum = B1+B2+B3+2*B5, Bt=[pmin>=t]
# pmax in {0,2,6,7,14}: maxsum = A1+A2+4*A3+A7+7*A8, At=[pmax>=t]
MIN_W = [(1, 1), (2, 1), (3, 1), (5, 2)]
MAX_W = [(1, 1), (2, 1), (3, 4), (7, 1), (8, 7)]

def build_window(counts=None, slot0_type=None, size_cap=None, small_min=None,
                 mins_cap=None, k1_exact=None, k3_zero=False, lmax=8):
    enc = Enc(); S = BN; O = len(OPTS)
    x = [[enc.new() for _ in range(O)] for _ in range(S)]
    for s in range(S):
        enc.add(x[s])
        for i in range(O):
            for j in range(i + 1, O):
                enc.add([-x[s][i], -x[s][j]])
    def lits_of(name):
        return [x[s][o] for s in range(S) for o in range(O) if OPTS[o]['short'] == name]
    if counts:
        for name, cnt in counts.items():
            enc.equals(lits_of(name), cnt)
    if k1_exact is not None:
        enc.equals(lits_of('K1'), k1_exact)
    if k3_zero:
        enc.equals(lits_of('K3'), 0)
    if small_min is not None:
        enc.atleast(lits_of('K1') + lits_of('K3'), small_min)
    def weighted_cap(values, cap):
        # sum over slots of values[chosen] <= cap, via per-slot value indicators
        items = []
        for s in range(S):
            # distinct nonzero values
            for v in sorted(set(values) - {0}):
                var = enc.new()
                for o in range(O):
                    enc.add([-x[s][o], var] if values[o] >= v else [-x[s][o], -var])
                # weight = gap to next lower distinct value handled by caller values list
                items.append((var, v, s))
        # rebuild with gap weights
        vals = sorted(set(values) - {0})
        gap = {}
        prev_v = 0
        for v in vals:
            gap[v] = v - prev_v; prev_v = v
        d = weighted_dp(enc, [(var, gap[v]) for var, v, s in items], cap + 1)
        enc.add([-d[cap + 1]])
    if size_cap is not None:
        weighted_cap([OPTS[o]['size'] for o in range(O)], size_cap)
    if mins_cap is not None:
        weighted_cap([sum(OPTS[o]['pmin']) for o in range(O)], mins_cap)
    if slot0_type:
        reps = [o for o in range(O) if OPTS[o]['short'] == slot0_type]
        enc.add([x[0][reps[0]]])
    # indicators
    bind = {}   # (s,pi,t) -> var [pmin>=t]
    aind = {}
    for s in range(S):
        for pi in range(3):
            for t, w in MIN_W:
                v = enc.new(); bind[(s, pi, t)] = v
                for o in range(O):
                    enc.add([-x[s][o], v] if OPTS[o]['pmin'][pi] >= t else [-x[s][o], -v])
            for t, w in MAX_W:
                v = enc.new(); aind[(s, pi, t)] = v
                for o in range(O):
                    enc.add([-x[s][o], v] if OPTS[o]['pmax'][pi] >= t else [-x[s][o], -v])
    ncons = 0
    for L, slots in cycles_lmax(lmax):
        targets = [T for T in (4, 8, 16, 32) if T >= L]
        if not targets:
            continue
        kmax_min = max(T - L + 1 for T in targets)
        kmax_max = max(T - L for T in targets)  # need [maxsum>=T-L] negated for short
        dmin = weighted_dp(enc, [(bind[(s, pi, t)], w) for s, pi in slots for t, w in MIN_W],
                           kmax_min) if kmax_min >= 1 else None
        dmax = weighted_dp(enc, [(aind[(s, pi, t)], w) for s, pi in slots for t, w in MAX_W],
                           kmax_max) if kmax_max >= 1 else None
        for T in targets:
            need_lo = T - L + 1
            if need_lo <= 0:
                continue
            y = enc.new()
            enc.add([-y, dmin[need_lo]])
            if T - L >= 1:
                enc.add([y, -dmax[T - L]])   # short: maxsum <= T-L-1
            else:
                enc.add([y])                  # short impossible
            qslots = [[x[s][o] for o in range(O) if OPTS[o]['short'] == 'Q15'] for s, pi in slots]
            if T == 32:
                for i in range(len(qslots)):
                    for j in range(i + 1, len(qslots)):
                        for a in qslots[i]:
                            for b in qslots[j]:
                                enc.add([y, -a, -b])
            if T == 16:
                for qs in qslots:
                    for a in qs:
                        enc.add([y, -a])
            ncons += 1
    return enc, x, dict(cycle_cons=ncons, cycles=len(cycles_lmax(lmax)))

def solve_proof(enc, x, proof_path=None, tl=600):
    import threading
    solver = Cadical195(bootstrap_with=enc.clauses, with_proof=bool(proof_path))
    timer = threading.Timer(tl, solver.interrupt)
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
            assert len(chosen) == 1
            assign.append(chosen[0])
        out['assign'] = assign
        out['sources'] = [OPTS[o]['short'] for o in assign]
        out['total_n'] = sum(OPTS[o]['size'] for o in assign)
    if proof_path and res is False:
        proof = solver.get_proof()
        with open(proof_path, 'w') as f:
            for line in proof:
                f.write(line + '\n')
        out['proof_lines'] = len(proof)
    solver.delete()
    return out

def rarest(counts):
    return min((c, n) for n, c in counts.items() if c > 0)[1]

if __name__ == '__main__':
    for lmax in (8, 10, 12):
        mix = dict(K1=0, K3=0, M7=0, B8=15, Q15=15)
        enc, x, info = build_window(counts=mix, slot0_type='B8', lmax=lmax)
        print('kawane lmax', lmax, info, 'vars', enc.top, 'clauses', len(enc.clauses), flush=True)
        r = solve_proof(enc, x, tl=120)
        print('kawane', r['status'], r['wall'], r.get('total_n'), flush=True)
        if r['status'] == 'SAT' and lmax == 12:
            print(verify_full(BN, BE, r['assign'], 'kawane_window_sat'))
        del enc
        mix = dict(K1=1, K3=4, M7=2, B8=4, Q15=19)
        enc, x, info = build_window(counts=mix, slot0_type=rarest(mix), lmax=lmax)
        print('hard lmax', lmax, info, 'vars', enc.top, 'clauses', len(enc.clauses), flush=True)
        r = solve_proof(enc, x, proof_path=f'/tmp/hard{lmax}.drup', tl=300)
        print('hard', {k: v for k, v in r.items() if k != 'assign'}, flush=True)
        del enc
        if r['status'] == 'UNSAT':
            break
