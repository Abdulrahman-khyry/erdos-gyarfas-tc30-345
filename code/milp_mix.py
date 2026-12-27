import sys, time, json
sys.path.insert(0,'../gadget_hunt_20261226'); sys.path.insert(0,'../open_points_20261226')
from attack import *
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix
def solve_milp_mix(bn,be,mix,tl=300):
    cycles=all_simple_cycles(bn,be); cyc=cycle_slots(bn,be,cycles)
    S,O=bn,len(OPTS); N=S*O
    rows,lb,ub=[],[],[]
    def add(coefs,lo,hi): rows.append(coefs); lb.append(lo); ub.append(hi)
    for s in range(S): add({s*O+o:1 for o in range(O)},1,1)
    for name,cnt in mix['counts'].items():
        add({s*O+o:1 for s in range(S) for o in range(O) if OPTS[o]['short']==name},cnt,cnt)
    present=[o for o in range(O) if mix['counts'][OPTS[o]['short']]>0]
    floor=min(min(OPTS[o]['pmin']) for o in present)
    for L,slots in cyc:
        if L>32: continue
        need=33-L
        if need<=L*floor: continue
        add({s*O+o:OPTS[o]['pmin'][pi] for s,pi in slots for o in range(O)},need,np.inf)
    rr,cc,vv=[],[],[]
    for r,coefs in enumerate(rows):
        for c,v in coefs.items(): rr.append(r);cc.append(c);vv.append(v)
    A=coo_matrix((vv,(rr,cc)),shape=(len(rows),N),dtype=float)
    t0=time.time()
    res=milp(np.zeros(N),integrality=np.ones(N),bounds=Bounds(0,1),
             constraints=LinearConstraint(A.tocsr(),lb,ub),
             options=dict(time_limit=tl,mip_rel_gap=0.0,presolve=True))
    wall=time.time()-t0
    out=dict(status={0:'SAT',2:'UNSAT'}.get(int(res.status),'UNKNOWN'),wall=round(wall,2),
             message=str(res.message)[:150],rows=len(rows))
    if res.x is not None and int(res.status) in (0,1):
        assign=[int(np.argmax(res.x[s*O:(s+1)*O])) for s in range(S)]
        out['assign']=assign; out['total_n']=sum(OPTS[o]['size'] for o in assign)
        out['verify']=verify_full(bn,be,assign,'milp_mix')
        out['status']='SAT'
    return out
if __name__=='__main__':
    bn,be=tutte_coxeter()
    for mix in mixes_for(30,344,mins_floor=282):
        print('MILP',mix,flush=True)
        r=solve_milp_mix(bn,be,mix,tl=300)
        print(' ->',r['status'],r['wall'],r.get('message'),flush=True)
        if r['status']=='SAT': print('*** CANDIDATE',r); break
