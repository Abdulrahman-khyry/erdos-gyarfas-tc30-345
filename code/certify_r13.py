import sys, os, json, time, gzip, hashlib
sys.path.insert(0, os.path.expanduser('~/workspace/erdos-gyarfas-tc30-345/code'))
os.environ.setdefault('TMPDIR', os.path.dirname(os.path.abspath(__file__)))
from window_sat2 import build_window, solve_proof, rarest
PKG=os.path.expanduser('~/workspace/erdos-gyarfas-tc30-345')
OUT=os.path.dirname(os.path.abspath(__file__))
def sha(b): return hashlib.sha256(b).hexdigest()
# next slowest uncertified window mixes (MILP walls), excl. 4 certified + mix0
NEXT=[(0,6,0,5,19),(0,8,0,2,20),(0,5,0,9,16),(1,5,0,6,18),(0,5,0,8,17),(1,6,0,3,20),(0,5,1,8,16),(1,5,0,5,19)] # excl 6 stuck, dedupe vs 80 certified
KEYS=['K1','K3','M7','B8','Q15']; SIZES=[1,3,7,8,15]
results=[]
for idx,tup in enumerate(NEXT):
    mix=dict(zip(KEYS,tup)); size=sum(a*s for a,s in zip(tup,SIZES))
    label=f'window_r13_{idx}_size{size}_'+'-'.join(map(str,tup))
    if os.path.exists(os.path.join(OUT,label+'.json')):
        print('skip',label,flush=True); continue
    t0=time.time()
    enc,x,info=build_window(counts=mix,slot0_type=rarest(mix),lmax=8)
    cnf=(f"p cnf {enc.top} {len(enc.clauses)}\n"+''.join(' '.join(map(str,c))+' 0\n' for c in enc.clauses)).encode()
    proof_path=os.path.join(OUT,label+'.drup')
    r=solve_proof(enc,x,proof_path=proof_path,tl=450)
    out=dict(label=label,counts=mix,size=size,slot0=rarest(mix),lmax=8,info=info,
             cnf_sha256=sha(cnf),**{k:v for k,v in r.items() if k!='assign'})
    if r['status']=='UNSAT':
        proof=open(proof_path,'rb').read(); out['proof_sha256']=sha(proof)
        out['proof_lines']=proof.count(b'\n')
        for name,data in [(label+'.cnf.gz',cnf),(label+'.drup.gz',proof)]:
            with gzip.open(os.path.join(PKG,name),'wb') as f: f.write(data)
            out[name+'_bytes']=os.path.getsize(os.path.join(PKG,name))
        os.remove(proof_path)
    json.dump(out,open(os.path.join(OUT,label+'.json'),'w'),indent=1)
    results.append(out)
    print(label,r['status'],'wall',round(time.time()-t0,1),flush=True)
    if r['status']=='SAT':
        print('SAT_ALARM',label,r.get('assign'),flush=True); break
json.dump(results,open(os.path.join(OUT,'r13_results.json'),'w'),indent=1)
print('DONE',[(r['label'],r['status']) for r in results],flush=True)
