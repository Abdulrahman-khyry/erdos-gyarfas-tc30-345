import sys, os, json, time, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from window_sat2 import weighted_dp, MIN_W, MAX_W, BN, BE, rarest
from attack import OPTS, Enc, verify_full
from common import all_simple_cycles
from cp_assign import cycle_slots
from pysat.solvers import Cadical195

_ALLCYC = None
def all_cycles():
    global _ALLCYC
    if _ALLCYC is None:
        _ALLCYC = cycle_slots(BN, BE, all_simple_cycles(BN, BE))
    return _ALLCYC

class WindowLazy:
    def __init__(self, counts=None, slot0_type=None, size_cap=None, small_min=None,
                 mins_cap=None, k1_exact=None, k3_zero=False):
        enc = Enc(); S = BN; O = len(OPTS)
        self.enc = enc; self.S = S; self.O = O
        x = [[enc.new() for _ in range(O)] for _ in range(S)]
        self.x = x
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
            vals = sorted(set(values) - {0})
            gap = {}; prev_v = 0
            for v in vals:
                gap[v] = v - prev_v; prev_v = v
            items = []
            for s in range(S):
                for v in vals:
                    var = enc.new()
                    for o in range(O):
                        enc.add([-x[s][o], var] if values[o] >= v else [-x[s][o], -var])
                    items.append((var, gap[v]))
            d = weighted_dp(enc, items, cap + 1)
            enc.add([-d[cap + 1]])
        if size_cap is not None:
            weighted_cap([OPTS[o]['size'] for o in range(O)], size_cap)
        if mins_cap is not None:
            weighted_cap([sum(OPTS[o]['pmin']) for o in range(O)], mins_cap)
        if slot0_type:
            reps = [o for o in range(O) if OPTS[o]['short'] == slot0_type]
            enc.add([x[0][reps[0]]])
        self.bind = {}; self.aind = {}
        for s in range(S):
            for pi in range(3):
                for t, w in MIN_W:
                    v = enc.new(); self.bind[(s, pi, t)] = v
                    for o in range(O):
                        enc.add([-x[s][o], v] if OPTS[o]['pmin'][pi] >= t else [-x[s][o], -v])
                for t, w in MAX_W:
                    v = enc.new(); self.aind[(s, pi, t)] = v
                    for o in range(O):
                        enc.add([-x[s][o], v] if OPTS[o]['pmax'][pi] >= t else [-x[s][o], -v])
        self.added = set()
        self.base_clauses = len(enc.clauses)

    def add_cycle(self, L, slots, T):
        key = (tuple(slots), T)
        if key in self.added:
            return False
        self.added.add(key)
        enc = self.enc; O = self.O; x = self.x
        need_lo = T - L + 1
        y = enc.new()
        dmin = weighted_dp(enc, [(self.bind[(s, pi, t)], w) for s, pi in slots for t, w in MIN_W], need_lo)
        enc.add([-y, dmin[need_lo]])
        if T - L >= 1:
            dmax = weighted_dp(enc, [(self.aind[(s, pi, t)], w) for s, pi in slots for t, w in MAX_W], T - L)
            enc.add([y, -dmax[T - L]])
        else:
            enc.add([y])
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
        return True

    def violations(self, assign, cap=40):
        out = []
        for L, slots in all_cycles():
            lo = L + sum(OPTS[assign[s]]['pmin'][pi] for s, pi in slots)
            hi = L + sum(OPTS[assign[s]]['pmax'][pi] for s, pi in slots)
            for T in (4, 8, 16, 32):
                if lo <= T <= hi:
                    out.append((L, slots, T))
                    if len(out) >= cap:
                        return out
        return out

    def solve(self, tl=120, proof=False):
        solver = Cadical195(bootstrap_with=self.enc.clauses, with_proof=proof)
        timer = threading.Timer(tl, solver.interrupt)
        t0 = time.time(); timer.start()
        try:
            res = solver.solve_limited(expect_interrupt=True)
        finally:
            timer.cancel()
        wall = time.time() - t0
        out = dict(status='SAT' if res else ('UNSAT' if res is False else 'UNKNOWN'),
                   wall=round(wall, 2))
        if res:
            model = set(solver.get_model())
            out['assign'] = [next(o for o, v in enumerate(self.x[s]) if v in model)
                             for s in range(self.S)]
        if proof and res is False:
            out['proof'] = solver.get_proof()
        solver.delete()
        return out

    def run(self, tl_total=600, proof_path=None, cnf_path=None, per_solve=120, add_cap=40):
        t0 = time.time(); iters = 0
        while True:
            if time.time() - t0 > tl_total:
                return dict(status='UNKNOWN', wall=round(time.time() - t0, 2), iters=iters,
                            added=len(self.added), clauses=len(self.enc.clauses), vars=self.enc.top)
            r = self.solve(tl=min(per_solve, max(5, tl_total - (time.time() - t0))))
            iters += 1
            if r['status'] != 'SAT':
                if r['status'] == 'UNSAT' and proof_path:
                    # re-solve final CNF with proof
                    r2 = self.solve(tl=max(60, tl_total - (time.time() - t0)), proof=True)
                    assert r2['status'] == 'UNSAT', r2
                    with open(proof_path, 'w') as f:
                        for line in r2['proof']:
                            f.write(line + '\n')
                    proof_lines = len(r2['proof'])
                else:
                    proof_lines = None
                if cnf_path:
                    with open(cnf_path, 'w') as f:
                        f.write(f"p cnf {self.enc.top} {len(self.enc.clauses)}\n")
                        for cl in self.enc.clauses:
                            f.write(' '.join(map(str, cl)) + ' 0\n')
                return dict(status=r['status'], wall=round(time.time() - t0, 2), iters=iters,
                            added=len(self.added), clauses=len(self.enc.clauses),
                            vars=self.enc.top, proof_lines=proof_lines)
            viol = self.violations(r['assign'], cap=add_cap)
            if not viol:
                return dict(status='SAT', wall=round(time.time() - t0, 2), iters=iters,
                            added=len(self.added), clauses=len(self.enc.clauses),
                            vars=self.enc.top, assign=r['assign'],
                            sources=[OPTS[o]['short'] for o in r['assign']],
                            total_n=sum(OPTS[o]['size'] for o in r['assign']))
            for L, slots, T in viol:
                self.add_cycle(L, slots, T)

if __name__ == '__main__':
    mix = dict(K1=0, K3=0, M7=0, B8=15, Q15=15)
    w = WindowLazy(counts=mix, slot0_type='B8')
    r = w.run(tl_total=300)
    print('kawane', {k: v for k, v in r.items() if k != 'assign'}, flush=True)
    if r['status'] == 'SAT':
        print(verify_full(BN, BE, r['assign'], 'kawane_lazy'))
    mix = dict(K1=1, K3=4, M7=2, B8=4, Q15=19)
    w = WindowLazy(counts=mix, slot0_type=rarest(mix))
    r = w.run(tl_total=600, proof_path='/tmp/hard_lazy.drup', cnf_path='/tmp/hard_lazy.cnf')
    print('hard', {k: v for k, v in r.items() if k != 'assign'}, flush=True)
