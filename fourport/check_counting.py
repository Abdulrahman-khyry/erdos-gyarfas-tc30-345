#!/usr/bin/env python3
"""Counting check: sum32 piece alone (any orientation per slot) is
infeasible on each listed 4-regular base 19/20/21.
For a base 5-cycle, let k = number of slots where the cycle uses a weak
port pair (path lengths 2..7; other pairs 7..15). Lifted cycle lengths
form the contiguous interval [5+35-5k, 5+75-8k]. If k>=2 this contains
32, so avoiding C32 forces k<=1 on every 5-cycle, hence total weak
incidences <= #5-cycles. But each vertex orientation puts its two weak
pairs on a perfect matching of its 4 incident edges, and summing the
minimum possible weak incidences over vertices exceeds #5-cycles."""
import json, itertools, os, sys
here = os.path.dirname(os.path.abspath(__file__))
bases = json.load(open(os.path.join(here, 'bases19_21.json')))
def cycles5(n, e):
    a = [[] for _ in range(n)]
    for x, y in e: a[x].append(y); a[y].append(x)
    out = []
    def dfs(s, v, path, seen):
        if len(path) == 5:
            if s in a[v] and path[1] < path[-1]: out.append(list(path))
            return
        for w in a[v]:
            if w > s and w not in seen: dfs(s, w, path + [w], seen | {w})
    for s in range(n): dfs(s, s, [s], {s})
    return out
ok = True
for name, b in bases.items():
    n, e = b['n'], [tuple(x) for x in b['edges']]
    c5 = cycles5(n, e)
    inc = {v: [] for v in range(n)}
    for ei, (u, v) in enumerate(e): inc[u].append(ei); inc[v].append(ei)
    eidx = {tuple(sorted(x)): i for i, x in enumerate(e)}
    pc = {v: {p: 0 for p in itertools.combinations(range(4), 2)} for v in range(n)}
    for c in c5:
        for idx, v in enumerate(c):
            e1 = eidx[tuple(sorted((v, c[idx - 1])))]
            e2 = eidx[tuple(sorted((v, c[(idx + 1) % 5])))]
            p = tuple(sorted((inc[v].index(e1), inc[v].index(e2))))
            pc[v][p] += 1
    matchings = [[(0,1),(2,3)], [(0,2),(1,3)], [(0,3),(1,2)]]
    total_min = sum(min(sum(pc[v][p] for p in m) for m in matchings) for v in range(n))
    print(f'{name}: n={n} C5={len(c5)} sum of per-vertex min weak incidences={total_min} '
          f'{"INFEASIBLE (counting)" if total_min > len(c5) else "not excluded"}')
    ok &= total_min > len(c5)
print('PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
