#!/usr/bin/env python3
"""Verify one DRUP certificate in this package. No solver is run.

Usage: verify_case.py LABEL
Checks SHA-256 of CNF/proof against manifest.json, decompresses both,
compiles drup_check.c (own checker, RUP+RAT+deletions), runs it, and
also runs a fake-proof control that must be rejected.
"""
import gzip, hashlib, json, os, subprocess, sys, tempfile, time

PKG = os.path.dirname(os.path.abspath(__file__))

def sha(b): return hashlib.sha256(b).hexdigest()

def main():
    label = sys.argv[1]
    man = json.load(open(os.path.join(PKG, 'manifest.json')))
    entry = next(e for e in man['certificates'] if e['label'] == label)
    cnf = gzip.open(os.path.join(PKG, label + '.cnf.gz'), 'rb').read()
    proof = gzip.open(os.path.join(PKG, label + '.drup.gz'), 'rb').read()
    print('cnf_sha256 match', sha(cnf) == entry['cnf_sha256'])
    print('proof_sha256 match', sha(proof) == entry['proof_sha256'])
    assert sha(cnf) == entry['cnf_sha256'] and sha(proof) == entry['proof_sha256']
    with tempfile.TemporaryDirectory() as td:
        binary = os.path.join(td, 'drup_check')
        subprocess.run(['gcc', '-O2', '-o', binary,
                        os.path.join(PKG, 'drup_check.c')], check=True)
        cnf_p = os.path.join(td, 'f.cnf'); proof_p = os.path.join(td, 'p.drup')
        open(cnf_p, 'wb').write(cnf); open(proof_p, 'wb').write(proof)
        # fake control: truncated proof must reject
        fake_p = os.path.join(td, 'fake.drup')
        open(fake_p, 'wb').write(b'\n'.join(proof.split(b'\n')[:100]) + b'\n')
        r = subprocess.run([binary, cnf_p, fake_p], capture_output=True, text=True)
        print('fake_control exit', r.returncode, r.stdout.strip()[-200:])
        assert r.returncode != 0
        t0 = time.time()
        r = subprocess.run([binary, cnf_p, proof_p], capture_output=True, text=True)
        print('checker exit', r.returncode, 'wall', round(time.time() - t0, 2))
        print(r.stdout.strip()[-500:])
        assert r.returncode == 0
    print('PASS', label)

if __name__ == '__main__':
    main()
