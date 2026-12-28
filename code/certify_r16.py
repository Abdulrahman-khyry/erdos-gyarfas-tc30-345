import sys, os, json, time, gzip, hashlib
sys.path.insert(0, os.path.expanduser('~/workspace/erdos-gyarfas-tc30-345/code'))
OUT = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault('TMPDIR', OUT)
from window_sat2 import build_window, solve_proof, rarest
PKG = os.path.expanduser('~/workspace/erdos-gyarfas-tc30-345')
def sha(b): return hashlib.sha256(b).hexdigest()
KEYS=['K1','K3','M7','B8','Q15']; SIZES=[1,3,7,8,15]
STUCK=[(2,4,1,4,19),(2,3,5,1,19),(1,5,4,1,19),(1,4,5,1,19),(1,6,2,1,20),(0,5,0,10,15)]

def run(label, kw, tl):
    jpath=os.path.join(OUT,label+'.json')
    if os.path.exists(jpath) and json.load(open(jpath)).get('status')=='UNSAT':
        print('skip',label,flush=True); return
    t0=time.time()
    enc,x,info=build_window(**kw)
    print(label,'built vars',enc.top,'clauses',len(enc.clauses),info,'buildwall',round(time.time()-t0,1),flush=True)
    cnf=(f"p cnf {enc.top} {len(enc.clauses)}\n"+''.join(' '.join(map(str,c))+' 0\n' for c in enc.clauses)).encode()
    proof_path=os.path.join(OUT,label+'.drup')
    r=solve_proof(enc,x,proof_path=proof_path,tl=tl)
    out=dict(label=label,kwargs=kw,info=info,cnf_sha256=sha(cnf),**{k:v for k,v in r.items() if k!='assign'})
    if r['status']=='UNSAT':
        proof=open(proof_path,'rb').read()
        out['proof_sha256']=sha(proof); out['proof_lines']=proof.count(b'\n')
        for name,data in [(label+'.cnf.gz',cnf),(label+'.drup.gz',proof)]:
            with gzip.open(os.path.join(PKG,name),'wb') as f: f.write(data)
            out[name+'_bytes']=os.path.getsize(os.path.join(PKG,name))
        os.remove(proof_path)
    elif os.path.exists(proof_path): os.remove(proof_path)
    json.dump(out,open(jpath,'w'),indent=1)
    print(label,r['status'],'wall',round(time.time()-t0,1),flush=True)
    if r['status']=='SAT':
        print('SAT_ALARM',label,r.get('assign'),r.get('sources'),r.get('total_n'),flush=True)
        json.dump(r,open(os.path.join(OUT,label+'_SAT.json'),'w'),indent=1)

if __name__=='__main__':
    idx=int(sys.argv[1]); lmax=int(sys.argv[2]) if len(sys.argv)>2 else 10
    tl=int(sys.argv[3]) if len(sys.argv)>3 else 100000
    if idx<6:
        tup=STUCK[idx]; mix=dict(zip(KEYS,tup)); size=sum(a*s for a,s in zip(tup,SIZES))
        label=f'window_stuck_size{size}_'+'-'.join(map(str,tup))
        run(label,dict(counts=mix,slot0_type=os.environ.get('SLOT0') or rarest(mix),lmax=lmax),tl)
    else:
        run('window_split_slot0K3',dict(size_cap=344,small_min=5,mins_cap=259,slot0_type='K3',lmax=lmax),tl)
