import sys, os, json, time, gzip, hashlib, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from attack import build, tutte_coxeter, mixes_for, tc30_aut_generators, add_lex_leader
from pysat.solvers import Cadical300

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, '..')
BN, BE = tutte_coxeter()
def sha(b): return hashlib.sha256(b).hexdigest()

# Lex-leader ONLY (no slot0 fix): sound, orbit minimum satisfies it.
# See ERRATUM.md for why the combination was unsound.
results = json.load(open(os.path.join(PKG, 'alllong_results.json')))
done = {r['label'] for r in results}
mixes = [m for m in mixes_for(30, 344)
         if m['counts']['K1'] + m['counts']['K3'] <= 4 and 8*m['mins'] - 2250 >= 0]
for i, mix in enumerate(mixes):
    label = f"alllong_mix{i}_size{mix['size']}"
    if label in done: continue
    enc, x, info = build(BN, BE, mix, mode='alllong', slot0_type=None)
    add_lex_leader(enc, x, tc30_aut_generators())
    info = dict(info, lex_leader='S6 generators, no slot0 fix')
    cnf = (f"p cnf {enc.top} {len(enc.clauses)}\n" +
           ''.join(' '.join(map(str, cl)) + ' 0\n' for cl in enc.clauses)).encode()
    solver = Cadical300(bootstrap_with=enc.clauses, with_proof=True)
    timer = threading.Timer(900, solver.interrupt); t0 = time.time(); timer.start()
    try: res = solver.solve_limited(expect_interrupt=True)
    finally: timer.cancel()
    wall = time.time() - t0
    out = dict(label=label, mix=mix, slot0=None, info=info, vars=enc.top,
               clauses=len(enc.clauses), wall=round(wall, 2),
               status='SAT' if res else ('UNSAT' if res is False else 'UNKNOWN'),
               cnf_sha256=sha(cnf))
    if res is False:
        proof = ('\n'.join(solver.get_proof()) + '\n').encode()
        out['proof_lines'] = proof.count(b'\n'); out['proof_sha256'] = sha(proof)
        with gzip.open(os.path.join(PKG, f'{label}.cnf.gz'), 'wb') as f: f.write(cnf)
        with gzip.open(os.path.join(PKG, f'{label}.drup.gz'), 'wb') as f: f.write(proof)
        out['cnf_gz_bytes'] = os.path.getsize(os.path.join(PKG, f'{label}.cnf.gz'))
        out['drup_gz_bytes'] = os.path.getsize(os.path.join(PKG, f'{label}.drup.gz'))
    solver.delete()
    print(label, out['status'], out['wall'], flush=True)
    results.append(out)
    json.dump(results, open(os.path.join(PKG, 'alllong_results.json'), 'w'), indent=1)
print('DONE', [r['status'] for r in results])
