import json, os, time
from attack import *
from window2 import solve_window_mix
bn,be=tutte_coxeter()
ms=[m for m in mixes_for(30,344) if m['counts']['K1']>=1 and m['counts']['K1']+m['counts']['K3']>=5 and m['mins']>=260]
ms.sort(key=lambda m:-m['mins'])
print('K1 mixes mins>=260:',len(ms),flush=True)
out='window2_k1.json'
res=json.load(open(out)) if os.path.exists(out) else []
done={tuple(sorted(r['mix']['counts'].items())) for r in res if r['status'] in ('UNSAT','SAT')}
for mix in ms:
    key=tuple(sorted(mix['counts'].items()))
    if key in done: continue
    r=solve_window_mix(bn,be,mix,tl=300,label='tc30k1')
    res.append(r); json.dump(res,open(out,'w'),indent=1,default=str)
    if r['status']=='SAT':
        print('*** CANDIDATE <345',r['verify']['n'],r['verify']['sha256'],flush=True); break
from collections import Counter
print('final',Counter(r['status'] for r in res),'of',len(ms),flush=True)
