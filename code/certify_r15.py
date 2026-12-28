import sys, os, json, time, gzip, hashlib
sys.path.insert(0, os.path.expanduser('~/workspace/erdos-gyarfas-tc30-345/code'))
os.environ.setdefault('TMPDIR', os.path.dirname(os.path.abspath(__file__)))
from window_sat2 import build_window, solve_proof, rarest
PKG = os.path.expanduser('~/workspace/erdos-gyarfas-tc30-345')
OUT = os.path.dirname(os.path.abspath(__file__))
def sha(b): return hashlib.sha256(b).hexdigest()

CASES = []
for k in range(30, 4, -1):
    CASES.append((f'window_split_noK3_K1eq{k}',
                  dict(size_cap=344, small_min=5, mins_cap=259, k1_exact=k,
                       k3_zero=True, slot0_type='K1', lmax=8), 900))
CASES.append(('window_split_slot0K3',
              dict(size_cap=344, small_min=5, mins_cap=259,
                   slot0_type='K3', lmax=12), 1800))
KEYS = ['K1', 'K3', 'M7', 'B8', 'Q15']; SIZES = [1, 3, 7, 8, 15]
STUCK = [(2,4,1,4,19),(2,3,5,1,19),(1,5,4,1,19),(1,4,5,1,19),(1,6,2,1,20),(0,5,0,10,15)]
for tup in STUCK:
    mix = dict(zip(KEYS, tup)); size = sum(a*s for a, s in zip(tup, SIZES))
    CASES.append((f'window_stuck_size{size}_' + '-'.join(map(str, tup)),
                  dict(counts=mix, slot0_type=rarest(mix), lmax=8), 1800))

results = []
for label, kw, tl in CASES:
    jpath = os.path.join(OUT, label + '.json')
    if os.path.exists(jpath):
        prev = json.load(open(jpath))
        if prev.get('status') == 'UNSAT':
            print('skip', label, flush=True); results.append(prev); continue
    t0 = time.time()
    enc, x, info = build_window(**kw)
    cnf = (f"p cnf {enc.top} {len(enc.clauses)}\n" +
           ''.join(' '.join(map(str, c)) + ' 0\n' for c in enc.clauses)).encode()
    proof_path = os.path.join(OUT, label + '.drup')
    r = solve_proof(enc, x, proof_path=proof_path, tl=tl)
    out = dict(label=label, kwargs={k: v for k, v in kw.items()}, info=info,
               cnf_sha256=sha(cnf), **{k: v for k, v in r.items() if k != 'assign'})
    if r['status'] == 'UNSAT':
        proof = open(proof_path, 'rb').read()
        out['proof_sha256'] = sha(proof); out['proof_lines'] = proof.count(b'\n')
        for name, data in [(label + '.cnf.gz', cnf), (label + '.drup.gz', proof)]:
            with gzip.open(os.path.join(PKG, name), 'wb') as f: f.write(data)
            out[name + '_bytes'] = os.path.getsize(os.path.join(PKG, name))
        os.remove(proof_path)
    elif os.path.exists(proof_path):
        os.remove(proof_path)
    json.dump(out, open(jpath, 'w'), indent=1)
    results.append(out)
    print(label, r['status'], 'wall', round(time.time() - t0, 1), flush=True)
    if r['status'] == 'SAT':
        print('SAT_ALARM', label, r.get('assign'), r.get('sources'), flush=True)
        json.dump(results, open(os.path.join(OUT, 'r15_results.json'), 'w'), indent=1)
        sys.exit(2)
    json.dump(results, open(os.path.join(OUT, 'r15_results.json'), 'w'), indent=1)
print('DONE', [(r['label'], r['status']) for r in results], flush=True)
