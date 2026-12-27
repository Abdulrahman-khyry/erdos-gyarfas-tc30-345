import sys, time, json, itertools
sys.path.insert(0,'../gadget_hunt_20261226'); sys.path.insert(0,'../open_points_20261226')
from attack import *
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix

def solve_window_mix(bn, be, mix, tl=180, lmax=12, objective='y', slot0_fix=True,
                     cuts=True, label=''):
    """Fixed-mix window MILP, active cycles L<=lmax, lazy add violated.
    Returns dict status SAT/UNSAT/UNKNOWN (UNSAT exact: subset infeasible)."""
    t00=time.time()
    cycles=all_simple_cycles(bn,be); cyc=cycle_slots(bn,be,cycles)
    active=[i for i,(L,_) in enumerate(cyc) if L<=lmax]
    S,O=bn,len(OPTS)
    counts=mix['counts']
    # tight per-L bounds from mix multisets
    pmaxs=sorted([0]*counts['K1']+[2]*counts['K3']+[6]*counts['M7']+[7]*counts['B8']+[14]*counts['Q15'],reverse=True)
    pmins_lo=sorted([0]*counts['K1']+[1]*counts['K3']+[2]*counts['M7']+[2]*counts['B8']+[3]*counts['Q15'])
    for it in range(8):
        y_index={}
        for i in active:
            L,slots=cyc[i]
            lo=L+sum(pmins_lo[:L]); hi=L+sum(pmaxs[:L])
            for T in (4,8,16,32):
                if lo<=T<=hi: y_index[(i,T)]=len(y_index)
        nx=S*O; N=nx+len(y_index)
        rows,lb,ub=[],[],[]
        def add(coefs,lo,hi): rows.append(coefs); lb.append(lo); ub.append(hi)
        for s in range(S): add({s*O+o:1 for o in range(O)},1,1)
        for nm,cnt in counts.items():
            add({s*O+o:1 for s in range(S) for o in range(O) if OPTS[o]['short']==nm},cnt,cnt)
        if slot0_fix:
            # arc-transitive bases only (TC30, McGee): fix rarest present type at slot0
            present=[nm for nm in ('K1','K3','M7','B8','Q15') if counts[nm]>0]
            fix=slot0_fix if isinstance(slot0_fix,str) else min(present,key=lambda nm:counts[nm])
            reps=[o for o in range(O) if OPTS[o]['short']==fix]
            add({reps[0]:1},1,1)
        for (i,T),yi in y_index.items():
            L,slots=cyc[i]; K=T-L
            c1={};c2={}
            for s,pi in slots:
                for o in range(O):
                    c1[s*O+o]=OPTS[o]['pmin'][pi]; c2[s*O+o]=OPTS[o]['pmax'][pi]
            M1=max(0,(K+1)-sum(pmins_lo[:L])); M2=max(0,sum(pmaxs[:L])-(K-1))
            c1[nx+yi]=M1; add(c1,K+1,np.inf)
            c2[nx+yi]=M2; add(c2,-np.inf,K-1+M2)
            if cuts:
                qvars={s*O+o:1 for s,pi in slots for o in range(O) if OPTS[o]['short']=='Q15'}
                if T==32:
                    # y=1 => maxsum<=31-L<=23 => at most 1 Q15 (2*14=28)
                    cc=dict(qvars); cc[nx+yi]=L-1; add(cc,-np.inf,L)
                if T==16:
                    # y=1 => maxsum<=15-L => no Q15; big count bounded
                    cc=dict(qvars); cc[nx+yi]=L; add(cc,-np.inf,L)
                    bigcap=max(0,(15-L)//6)
                    cc={s*O+o:1 for s,pi in slots for o in range(O) if OPTS[o]['short'] in ('M7','B8','Q15')}
                    cc[nx+yi]=L-bigcap; add(cc,-np.inf,L)
        rr,cc2,vv=[],[],[]
        for r,coefs in enumerate(rows):
            for c,v in coefs.items(): rr.append(r);cc2.append(c);vv.append(v)
        A=coo_matrix((vv,(rr,cc2)),shape=(len(rows),N),dtype=float)
        c=np.zeros(N)
        if objective=='y':
            for (i,T),yi in y_index.items(): c[nx+yi]=10 if T==32 else 1
        t0=time.time()
        res=milp(c,integrality=np.ones(N),bounds=Bounds(0,1),
                 constraints=LinearConstraint(A.tocsr(),lb,ub),
                 options=dict(time_limit=tl,mip_rel_gap=0.0,presolve=True))
        wall=time.time()-t0
        status={0:'SAT',2:'UNSAT'}.get(int(res.status),'UNKNOWN')
        print(label,counts,'size',mix['size'],'mins',mix['mins'],'iter',it,'active',len(active),
              status,'wall',round(wall,1),'obj',res.fun,flush=True)
        if status=='UNSAT':
            return dict(mix=mix,status='UNSAT',wall=round(time.time()-t00,1))
        if res.x is None:
            return dict(mix=mix,status='UNKNOWN',wall=round(time.time()-t00,1))
        assign=[int(np.argmax(res.x[s*O:(s+1)*O])) for s in range(S)]
        viol=[]
        for i,(L,slots) in enumerate(cyc):
            lo=L+sum(OPTS[assign[s]]['pmin'][pi] for s,pi in slots)
            hi=L+sum(OPTS[assign[s]]['pmax'][pi] for s,pi in slots)
            if any(lo<=T<=hi for T in (4,8,16,32)): viol.append(i)
        print('  viol',len(viol),flush=True)
        if not viol:
            v=verify_full(bn,be,assign,label+'_window2')
            return dict(mix=mix,status='SAT',assign=assign,verify=v,wall=round(time.time()-t00,1))
        aset=set(active); new=[i for i in viol if i not in aset]
        if not new: return dict(mix=mix,status='BUG',wall=round(time.time()-t00,1))
        new.sort(key=lambda i:len(cycles[i])); active+=new[:3000]
    return dict(mix=mix,status='UNKNOWN_iters',wall=round(time.time()-t00,1))

def mix_of(k1,k3,m7,b8,q):
    return dict(counts=dict(K1=k1,K3=k3,M7=m7,B8=b8,Q15=q),
                size=k1+3*k3+7*m7+8*b8+15*q, mins=3*k3+7*m7+8*b8+11*q)

if __name__=='__main__':
    bn,be=tutte_coxeter()
    # SAT control: Kawane mix size345
    r=solve_window_mix(bn,be,mix_of(0,0,0,15,15),tl=120,label='ctrl345')
    print('CTRL345',r['status'],r.get('verify',{}).get('n'),flush=True)
    # UNSAT control known
    r=solve_window_mix(bn,be,mix_of(0,5,0,7,18),tl=120,label='ctrlUNSAT')
    print('CTRLUNSAT',r['status'],r['wall'],flush=True)
    # UNKNOWN K1 mix benchmark
    r=solve_window_mix(bn,be,mix_of(1,4,2,4,19),tl=180,label='benchK1')
    print('BENCHK1',r['status'],r['wall'],flush=True)
    json.dump(r,open('bench_k1.json','w'),indent=1,default=str)
