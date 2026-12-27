import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
DROP = {'N7', 'W8'}

def cycle_slots(base_n, base_edges, cycles):
    inc = {v: [] for v in range(base_n)}
    for ei, (u, v) in enumerate(base_edges):
        inc[u].append(ei); inc[v].append(ei)
    for v in inc: inc[v].sort()
    eidx = {tuple(sorted(e)): i for i, e in enumerate(base_edges)}
    out = []
    for cyc in cycles:
        L = len(cyc); slots = []
        for idx, v in enumerate(cyc):
            e1 = eidx[tuple(sorted((v, cyc[idx-1])))]
            e2 = eidx[tuple(sorted((v, cyc[(idx+1) % L])))]
            p, q = inc[v].index(e1), inc[v].index(e2)
            pi = {(0,1):0,(1,0):0,(0,2):1,(2,0):1,(1,2):2,(2,1):2}[(p,q)]
            slots.append((v, pi))
        out.append((L, slots))
    return out


def solve_cp(base_n, base_edges, gadgets, opts_all, n_cap, targets,
             time_limit=600, cycles_override=None, fix_slot0_sources=None):
    opts = [o for o in opts_all if o['source'] not in DROP]
    orig = [i for i, o in enumerate(opts_all) if o['source'] not in DROP]
    O = len(opts); S = base_n
    cycles = cycles_override if cycles_override is not None else all_simple_cycles(base_n, base_edges)
    cyc = cycle_slots(base_n, base_edges, cycles)
    cons = []  # (T-L, [(slot, pi),...])
    for (L, slots) in cyc:
        for T in targets:
            lo = L + sum(min(o['pmin'][pi] for o in opts) for _, pi in slots)
            hi = L + sum(max(o['pmax'][pi] for o in opts) for _, pi in slots)
            if lo <= T <= hi:
                cons.append((T - L, slots))
    slot_cons = [[] for _ in range(S)]
    for ci, (K, slots) in enumerate(cons):
        for s, pi in slots: slot_cons[s].append(ci)
    sizes = [o['size'] for o in opts]
    t0 = time.time(); nodes = [0]; deadline = t0 + time_limit
    solution = [None]

    def propagate(dom):
        """dom: list of sets. Returns new dom or None if contradiction."""
        dom = [set(d) for d in dom]
        changed = True
        while changed:
            changed = False
            # size budget
            min_rest = [min(sizes[o] for o in dom[s]) for s in range(S)]
            tot_min = sum(min_rest)
            if tot_min > n_cap: return None
            for s in range(S):
                budget = n_cap - (tot_min - min_rest[s])
                nd = {o for o in dom[s] if sizes[o] <= budget}
                if not nd: return None
                if nd != dom[s]: dom[s] = nd; changed = True
            # cycle constraints
            for (K, slots) in cons:
                # possible ranges
                max_minsum = sum(max(opts[o]['pmin'][pi] for o in dom[s]) for s, pi in slots)
                min_maxsum = sum(min(opts[o]['pmax'][pi] for o in dom[s]) for s, pi in slots)
                a_possible = max_minsum >= K + 1      # minsum >= K+1
                b_possible = min_maxsum <= K - 1      # maxsum <= K-1
                if not a_possible and not b_possible: return None
                if a_possible and not b_possible:
                    # force A: each slot pmin >= K+1 - (max_minsum - own max)
                    for s, pi in slots:
                        own_max = max(opts[o]['pmin'][pi] for o in dom[s])
                        need = K + 1 - (max_minsum - own_max)
                        nd = {o for o in dom[s] if opts[o]['pmin'][pi] >= need}
                        if not nd: return None
                        if nd != dom[s]: dom[s] = nd; changed = True
                elif b_possible and not a_possible:
                    for s, pi in slots:
                        own_min = min(opts[o]['pmax'][pi] for o in dom[s])
                        allow = K - 1 - (min_maxsum - own_min)
                        nd = {o for o in dom[s] if opts[o]['pmax'][pi] <= allow}
                        if not nd: return None
                        if nd != dom[s]: dom[s] = nd; changed = True
        return dom

    def search(dom):
        if solution[0] is not None: return True
        if time.time() > deadline: return False
        nodes[0] += 1
        dom = propagate(dom)
        if dom is None: return False
        # MRV
        cand = [(len(dom[s]), s) for s in range(S) if len(dom[s]) > 1]
        if not cand:
            solution[0] = [next(iter(dom[s])) for s in range(S)]
            return True
        _, s = min(cand)
        # value order: larger size first (big gadgets constrain cycles), then pmin sum
        order = sorted(dom[s], key=lambda o: (-sizes[o], -sum(opts[o]['pmin'])))
        for o in order:
            nd = [set(d) for d in dom]; nd[s] = {o}
            if search(nd): return True
            if time.time() > deadline: return False
        return False

    dom0 = [set(range(O)) for _ in range(S)]
    if fix_slot0_sources:
        dom0[0] = {o for o in range(O) if opts[o]['source'] in fix_slot0_sources}
    search(dom0)
    wall = time.time() - t0
    if solution[0] is not None:
        assign = [orig[o] for o in solution[0]]
        return dict(status='SAT', wall=round(wall, 2), nodes=nodes[0],
                    constraints=len(cons), cycles=len(cycles), opts=O,
                    assign_opts=assign,
                    total_n=sum(opts_all[o]['size'] for o in assign),
                    sources=[opts_all[o]['source'] for o in assign])
    status = 'UNKNOWN' if time.time() > deadline else 'UNSAT'
    return dict(status=status, wall=round(wall, 2), nodes=nodes[0],
                constraints=len(cons), cycles=len(cycles), opts=O)
