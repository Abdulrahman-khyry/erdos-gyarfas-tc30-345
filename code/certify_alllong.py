import sys, os, json, time, gzip, hashlib, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from attack import build, tutte_coxeter, mixes_for, OPTS
from pysat.solvers import Cadical300 as Cadical195

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, '..')
os.makedirs(PKG, exist_ok=True)
BN, BE = tutte_coxeter()

def sha(b): return hashlib.sha256(b).hexdigest()

def certify_mix(mix, label, tl=600):
    slot0 = min((c, n) for n, c in mix['counts'].items() if c > 0)[1]
    enc, x, info = build(BN, BE, mix, mode='alllong', slot0_type=slot0)
    # ERRATUM 2026-12-27: lex-leader removed. Combining slot0=rarest-piece
    # fix with lex-leader (B8 option index < Q15) over-constrained mix 338
    # (forced an extra Q15). Slot0 fix alone is sound by vertex-transitivity.
    info = dict(info, lex_leader=None)
    cnf_lines = [f"p cnf {enc.top} {len(enc.clauses)}\n"] + \
                [' '.join(map(str, cl)) + ' 0\n' for cl in enc.clauses]
    cnf = ''.join(cnf_lines).encode()
    solver = Cadical195(bootstrap_with=enc.clauses, with_proof=True)
    timer = threading.Timer(tl, solver.interrupt); t0 = time.time(); timer.start()
    try:
        res = solver.solve_limited(expect_interrupt=True)
    finally:
        timer.cancel()
    wall = time.time() - t0
    out = dict(label=label, mix=mix, slot0=slot0, info=info, vars=enc.top,
               clauses=len(enc.clauses), wall=round(wall, 2),
               status='SAT' if res else ('UNSAT' if res is False else 'UNKNOWN'),
               cnf_sha256=sha(cnf))
    if res is False:
        proof = ('\n'.join(solver.get_proof()) + '\n').encode()
        out['proof_lines'] = proof.count(b'\n')
        out['proof_sha256'] = sha(proof)
        with gzip.open(os.path.join(PKG, f'{label}.cnf.gz'), 'wb') as f: f.write(cnf)
        with gzip.open(os.path.join(PKG, f'{label}.drup.gz'), 'wb') as f: f.write(proof)
        out['cnf_gz_bytes'] = os.path.getsize(os.path.join(PKG, f'{label}.cnf.gz'))
        out['drup_gz_bytes'] = os.path.getsize(os.path.join(PKG, f'{label}.drup.gz'))
    solver.delete()
    print(label, out['status'], out['wall'], 'clauses', out['clauses'],
          'proof_lines', out.get('proof_lines'), flush=True)
    return out

if __name__ == '__main__':
    mixes = [m for m in mixes_for(30, 344)
             if m['counts']['K1'] + m['counts']['K3'] <= 4]
    # counting: alllong floor argument restricts to these; print all small<=4 size<=344
    print('small<=4 mixes size<=344:', len(mixes))
    results = json.load(open(os.path.join(PKG,'alllong_results.json'))) if os.path.exists(os.path.join(PKG,'alllong_results.json')) else []
    done={r['label'] for r in results}
    # The 4 mixes passing surplus counting (REPORT): mins>=282ish; certify those 4.
    # Others are excluded by counting identity in NOTE; still list them.
    target = [m for m in mixes if 8 * m['mins'] - 2250 >= 0]
    print('surplus>=0 target mixes:', len(target))
    for i, m in enumerate(target):
        label = f"alllong_mix{i}_size{m['size']}"
        if label in done: continue
        results.append(certify_mix(m, label))
        json.dump(results, open(os.path.join(PKG, 'alllong_results.json'), 'w'), indent=1)
    print('DONE', [r['status'] for r in results])
