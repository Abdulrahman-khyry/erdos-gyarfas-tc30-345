import sys, time, json
sys.path.insert(0,'../gadget_hunt_20261226'); sys.path.insert(0,'../open_points_20261226')
from attack import *
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix

def solve_window_generic(bn, be, cap=344, tl=300, lmax=12, label='gen',
                         mins_cap=None, mins_floor=None, small_floor=0,
                         slot0_type=None, objective='maxmins', type_bounds=None):
    """Generic window MILP: size<=cap, optional mins/small constraints.
    slot0_type only for arc-transitive bases. UNSAT exact (subset infeasible).
    SAT verified full oracle; candidate if n<345."""
    t00=time.time()
    cycles=all_simple_cycles(bn,be); cyc=cycle_slots(bn,be,cycles)
    active=[i for i,(L,_) in enumerate(cyc) if L<=lmax]
    S,O=bn,len(OPTS)
    for it in range(8):
        y_index={}
        for i in active:
            L,slots=cyc[i]
            lo=L; hi=L+14*L
            for T in (4,8,16,32):
                if lo<=T<=hi: y_index[(i,T)]=len(y_index)
        nx=S*O; N=nx+len(y_index)
        rows,lb,ub=[],[],[]
        def add(coefs,lo,hi): rows.append(coefs); lb.append(lo); ub.append(hi)
        for s in range(S): add({s*O+o:1 for o in range(O)},1,1)
        add({s*O+o:OPTS[o]['size'] for s in range(S) for o in range(O)},0,cap)
        if mins_cap is not None:
            add({s*O+o:sum(OPTS[o]['pmin']) for s in range(S) for o in range(O)},0,mins_cap)
        if mins_floor is not None:
            add({s*O+o:sum(OPTS[o]['pmin']) for s in range(S) for o in range(O)},mins_floor,np.inf)
        if small_floor:
            add({s*O+o:1 for s in range(S) for o in range(O) if OPTS[o]['short'] in ('K1','K3')},small_floor,np.inf)
        if type_bounds:
            for nm,(lo,hi) in type_bounds.items():
                add({s*O+o:1 for s in range(S) for o in range(O) if OPTS[o]['short']==nm},lo,hi)
        if slot0_type:
            reps=[o for o in range(O) if OPTS[o]['short']==slot0_type]
            add({reps[0]:1},1,1)
        for (i,T),yi in y_index.items():
            L,slots=cyc[i]; K=T-L
            c1={};c2={}
            for s,pi in slots:
                for o in range(O):
                    c1[s*O+o]=OPTS[o]['pmin'][pi]; c2[s*O+o]=OPTS[o]['pmax'][pi]
            M1=K+1; M2=max(0,14*L-(K-1))
            c1[nx+yi]=M1; add(c1,K+1,np.inf)
            c2[nx+yi]=M2; add(c2,-np.inf,K-1+M2)
            qvars={s*O+o:1 for s,pi in slots for o in range(O) if OPTS[o]['short']=='Q15'}
            if T==32:
                cc=dict(qvars); cc[nx+yi]=L-1; add(cc,-np.inf,L)
            if T==16:
                cc=dict(qvars); cc[nx+yi]=L; add(cc,-np.inf,L)
                bigcap=max(0,(15-L)//6)
                cc={s*O+o:1 for s,pi in slots for o in range(O) if OPTS[o]['short'] in ('M7','B8','Q15')}
                cc[nx+yi]=L-bigcap; add(cc,-np.inf,L)
        rr,cc2,vv=[],[],[]
        for r,coefs in enumerate(rows):
            for c,v in coefs.items(): rr.append(r);cc2.append(c);vv.append(v)
        A=coo_matrix((vv,(rr,cc2)),shape=(len(rows),N),dtype=float)
        c=np.zeros(N)
        if objective=='maxmins':
            for s in range(S):
                for o in range(O): c[s*O+o]=-sum(OPTS[o]['pmin'])
            for (i,T),yi in y_index.items(): c[nx+yi]=0.01
        elif objective=='minsize':
            for s in range(S):
                for o in range(O): c[s*O+o]=OPTS[o]['size']
        elif objective=='y':
            for (i,T),yi in y_index.items(): c[nx+yi]=10 if T==32 else 1
        t0=time.time()
        res=milp(c,integrality=np.ones(N),bounds=Bounds(0,1),
                 constraints=LinearConstraint(A.tocsr(),lb,ub),
                 options=dict(time_limit=tl,mip_rel_gap=0.0,presolve=True))
        wall=time.time()-t0
        status={0:'SAT',2:'UNSAT'}.get(int(res.status),'UNKNOWN')
        print(label,'iter',it,'active',len(active),status,'wall',round(wall,1),
              'obj',res.fun,'dual',getattr(res,'mip_dual_bound',None),flush=True)
        if status=='UNSAT':
            return dict(label=label,status='UNSAT',wall=round(time.time()-t00,1))
        if res.x is None:
            return dict(label=label,status='UNKNOWN',wall=round(time.time()-t00,1),
                        dual=getattr(res,'mip_dual_bound',None))
        assign=[int(np.argmax(res.x[s*O:(s+1)*O])) for s in range(S)]
        total=int(sum(OPTS[o]['size'] for o in assign))
        mins=int(sum(sum(OPTS[o]['pmin']) for o in assign))
        viol=[]
        for i,(L,slots) in enumerate(cyc):
            lo=L+sum(OPTS[assign[s]]['pmin'][pi] for s,pi in slots)
            hi=L+sum(OPTS[assign[s]]['pmax'][pi] for s,pi in slots)
            if any(lo<=T<=hi for T in (4,8,16,32)): viol.append(i)
        print('  incumbent n',total,'mins',mins,'viol',len(viol),
              Counter(OPTS[o]['short'] for o in assign),flush=True)
        if not viol:
            v=verify_full(bn,be,assign,label+'_generic')
            return dict(label=label,status='SAT',total_n=total,mins=mins,assign=assign,
                        verify=v,wall=round(time.time()-t00,1))
        aset=set(active); new=[i for i in viol if i not in aset]
        if not new: return dict(label=label,status='BUG',wall=round(time.time()-t00,1))
        new.sort(key=lambda i:len(cycles[i])); active+=new[:3000]
    return dict(label=label,status='UNKNOWN_iters',wall=round(time.time()-t00,1))
