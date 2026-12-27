import sys, os, time, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from window_lazy import WindowLazy, all_cycles
from window_sat2 import BN, BE, rarest
from attack import OPTS, verify_full
from pysat.solvers import Cadical300 as Cadical195

def run_incremental(w, tl_total=600, proof_path=None, cnf_path=None, add_cap=40, log=False):
    t0 = time.time(); iters = 0
    solver = Cadical195(bootstrap_with=w.enc.clauses)
    sent = len(w.enc.clauses)
    while True:
        if time.time() - t0 > tl_total:
            solver.delete()
            return dict(status='UNKNOWN', wall=round(time.time()-t0,2), iters=iters,
                        added=len(w.added), clauses=len(w.enc.clauses), vars=w.enc.top)
        timer = threading.Timer(max(5, tl_total-(time.time()-t0)), solver.interrupt)
        timer.start()
        try:
            res = solver.solve_limited(expect_interrupt=True)
        finally:
            timer.cancel()
        iters += 1
        if res is False:
            solver.delete()
            out = dict(status='UNSAT', wall=round(time.time()-t0,2), iters=iters,
                       added=len(w.added), clauses=len(w.enc.clauses), vars=w.enc.top)
            if cnf_path:
                with open(cnf_path,'w') as f:
                    f.write(f"p cnf {w.enc.top} {len(w.enc.clauses)}\n")
                    for cl in w.enc.clauses:
                        f.write(' '.join(map(str,cl))+' 0\n')
            if proof_path:
                # final from-scratch proof solve on accumulated CNF
                s2 = Cadical195(bootstrap_with=w.enc.clauses, with_proof=True)
                timer = threading.Timer(max(60, tl_total-(time.time()-t0)), s2.interrupt)
                timer.start()
                try:
                    res2 = s2.solve_limited(expect_interrupt=True)
                finally:
                    timer.cancel()
                out['proof_status'] = 'UNSAT' if res2 is False else ('SAT' if res2 else 'UNKNOWN')
                out['proof_wall'] = round(time.time()-t0,2)
                if res2 is False:
                    proof = s2.get_proof()
                    with open(proof_path,'w') as f:
                        for line in proof:
                            f.write(line+'\n')
                    out['proof_lines'] = len(proof)
                s2.delete()
            return out
        if res is None:
            solver.delete()
            return dict(status='UNKNOWN', wall=round(time.time()-t0,2), iters=iters,
                        added=len(w.added), clauses=len(w.enc.clauses), vars=w.enc.top)
        model = set(solver.get_model())
        assign = [next(o for o,v in enumerate(w.x[s]) if v in model) for s in range(w.S)]
        viol = w.violations(assign, cap=add_cap)
        if log:
            print(iters, 'viol', len(viol), 'added', len(w.added),
                  'wall', round(time.time()-t0,1), flush=True)
        if not viol:
            solver.delete()
            return dict(status='SAT', wall=round(time.time()-t0,2), iters=iters,
                        added=len(w.added), clauses=len(w.enc.clauses), vars=w.enc.top,
                        assign=assign, sources=[OPTS[o]['short'] for o in assign],
                        total_n=sum(OPTS[o]['size'] for o in assign))
        for L, slots, T in viol:
            w.add_cycle(L, slots, T)
        solver.append_formula(w.enc.clauses[sent:])
        sent = len(w.enc.clauses)

if __name__ == '__main__':
    mix = dict(K1=0,K3=0,M7=0,B8=15,Q15=15)
    w = WindowLazy(counts=mix, slot0_type='B8')
    r = run_incremental(w, tl_total=300, log=True)
    print('kawane', {k:v for k,v in r.items() if k!='assign'}, flush=True)
    if r['status']=='SAT':
        print(verify_full(BN,BE,r['assign'],'kawane_lazy2'))
    mix = dict(K1=1,K3=4,M7=2,B8=4,Q15=19)
    w = WindowLazy(counts=mix, slot0_type=rarest(mix))
    r = run_incremental(w, tl_total=600, proof_path='/tmp/hard_lazy2.drup',
                        cnf_path='/tmp/hard_lazy2.cnf', log=True)
    print('hard', {k:v for k,v in r.items() if k!='assign'}, flush=True)
