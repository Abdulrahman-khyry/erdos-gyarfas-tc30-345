#!/usr/bin/env python3
"""Independent checker for the sum32 4-port piece. No dependencies.
Recomputes port-pair simple-path length sets and internal cycle counts
4/8/16 from the edge list in sum32_piece.json and compares to the claim."""
import json, itertools, os, sys
here = os.path.dirname(os.path.abspath(__file__))
g = json.load(open(os.path.join(here, 'sum32_piece.json')))
n, edges = g['n'], [tuple(e) for e in g['edges']]
adj = [[] for _ in range(n)]
for a, b in edges:
    adj[a].append(b); adj[b].append(a)
def path_lengths(s, t):
    out = set()
    stack = [(s, {s}, 0)]
    while stack:
        v, seen, d = stack.pop()
        if v == t:
            out.add(d); continue
        for w in adj[v]:
            if w not in seen:
                stack.append((w, seen | {w}, d + 1))
    return sorted(out)
def cycle_count(L):
    cnt = 0
    for s in range(n):
        stack = [(s, [s], {s})]
        while stack:
            v, path, seen = stack.pop()
            if len(path) == L:
                if s in adj[v] and path[1] < path[-1]:
                    cnt += 1
                continue
            for w in adj[v]:
                if w > s and w not in seen:
                    stack.append((w, path + [w], seen | {w}))
    return cnt
ok = True
for i, j in itertools.combinations(g['ports'], 2):
    got = path_lengths(i, j)
    want = g['port_pair_path_lengths'][f'{i}{j}']
    print(f'pair {i}{j}: paths {got} claim {want} {"OK" if got == want else "MISMATCH"}')
    ok &= got == want
mins = [min(g['port_pair_path_lengths'][f'{i}{j}']) for i, j in itertools.combinations(g['ports'], 2)]
print('mins', mins, 'sum', sum(mins))
ok &= mins == g['port_pair_mins'] and sum(mins) == g['mins_sum'] == 32
for L in (4, 8, 16):
    c = cycle_count(L)
    print(f'internal C{L}: {c}')
    ok &= c == 0
degs = [len(a) for a in adj]
print('degrees', degs, 'ports deg2:', all(degs[p] == 2 for p in g['ports']),
      'others >=3:', all(degs[v] >= 3 for v in range(n) if v not in g['ports']))
ok &= all(degs[p] == 2 for p in g['ports'])
print('PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
