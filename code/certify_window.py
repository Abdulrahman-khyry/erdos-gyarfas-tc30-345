import sys, os, json, time, gzip, hashlib
sys.path.insert(0, os.path.expanduser('~/workspace/erdos-gyarfas-tc30-345/code'))
os.environ.setdefault('TMPDIR', os.path.expanduser('~/workspace/hermes-agent-lab/fakehome/erdos-gyarfas-campaign/work/window_certify_20261227'))
from window_sat2 import build_window, solve_proof, rarest
PKG=os.path.expanduser('~/workspace/erdos-gyarfas-tc30-345')
OUT=os.path.dirname(os.path.abspath(__file__))
def sha(b): return hashlib.sha256(b).hexdigest()
# 5 slowest UNSAT window mixes (window2_k1.json walls 130.4/98.1/77.6/63.9/61.7)
MIXES=[
 dict(K1=2,K3=4,M7=1,B8=4,Q15=19),
 dict(K1=3,K3=2,M7=3,B8=3,Q15=19),
 dict(K1=3,K3=2,M7=0,B8=7,Q15=18),
 dict(K1=3,K3=2,M7=2,B8=4,Q15=19),
 dict(K1=3,K3=3,M7=1,B8=3,Q15=20),
]
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='controls':
        for label,mix in [('kawane',dict(K1=0,K3=0,M7=0,B8=15,Q15=15)),
                          ('known_unsat',dict(K1=0,K3=5,M7=0,B8=7,Q15=18))]:
            enc,x,info=build_window(counts=mix,slot0_type=rarest(mix),lmax=8)
            r=solve_proof(enc,x,tl=300)
            print(label,info,r['status'],r['wall'],r.get('total_n'),flush=True)
    else:
        i=int(mode); mix=MIXES[i]
        size=sum(mix[k]*s for k,s in [('K1',1),('K3',3),('M7',7),('B8',8),('Q15',15)])
        label=f'window_mix{i}_size{size}'
        enc,x,info=build_window(counts=mix,slot0_type=rarest(mix),lmax=8)
        cnf=(f"p cnf {enc.top} {len(enc.clauses)}\n"+''.join(' '.join(map(str,c))+' 0\n' for c in enc.clauses)).encode()
        proof_path=os.path.join(OUT,label+'.drup')
        r=solve_proof(enc,x,proof_path=proof_path,tl=450)
        out=dict(label=label,counts=mix,size=size,slot0=rarest(mix),lmax=8,info=info,
                 cnf_sha256=sha(cnf),**{k:v for k,v in r.items() if k!='assign'})
        if r['status']=='UNSAT':
            proof=open(proof_path,'rb').read(); out['proof_sha256']=sha(proof)
            for name,data in [(label+'.cnf.gz',cnf),(label+'.drup.gz',proof)]:
                with gzip.open(os.path.join(PKG,name),'wb') as f: f.write(data)
                out[name+'_bytes']=os.path.getsize(os.path.join(PKG,name))
            os.remove(proof_path)
        json.dump(out,open(os.path.join(OUT,label+'.json'),'w'),indent=1)
        print(json.dumps(out),flush=True)
        if r['status']=='SAT': print('SAT_ALARM',r.get('assign'),flush=True)

def certify_lex(i, lmax=8, tl=900):
    from attack import add_lex_leader, tc30_aut_generators
    mix=MIXES[i]
    size=sum(mix[k]*s for k,s in [('K1',1),('K3',3),('M7',7),('B8',8),('Q15',15)])
    label=f'window_mix{i}_size{size}'
    enc,x,info=build_window(counts=mix,slot0_type=None,lmax=lmax)
    add_lex_leader(enc,x,tc30_aut_generators())
    info=dict(info,lex_leader='S6 generators, no slot0 fix')
    cnf=(f"p cnf {enc.top} {len(enc.clauses)}\n"+''.join(' '.join(map(str,c))+' 0\n' for c in enc.clauses)).encode()
    proof_path=os.path.join(OUT,label+'.drup')
    r=solve_proof(enc,x,proof_path=proof_path,tl=tl)
    out=dict(label=label,counts=mix,size=size,slot0=None,lmax=lmax,info=info,cnf_sha256=sha(cnf),
             **{k:v for k,v in r.items() if k!='assign'})
    if r['status']=='UNSAT':
        proof=open(proof_path,'rb').read(); out['proof_sha256']=sha(proof)
        for name,data in [(label+'.cnf.gz',cnf),(label+'.drup.gz',proof)]:
            with gzip.open(os.path.join(PKG,name),'wb') as f: f.write(data)
            out[name+'_bytes']=os.path.getsize(os.path.join(PKG,name))
        os.remove(proof_path)
    json.dump(out,open(os.path.join(OUT,label+'.json'),'w'),indent=1)
    print(json.dumps(out),flush=True)
    if r['status']=='SAT': print('SAT_ALARM',r.get('assign'),flush=True)
    return out
