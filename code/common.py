import itertools, hashlib, json
from collections import defaultdict

def adj(n, edges):
    a=[set() for _ in range(n)]
    for u,v in edges:
        a[u].add(v); a[v].add(u)
    return a

def cycle_count(n, edges, L):
    """exact count simple cycles length L"""
    a=adj(n,edges); cnt=0
    # DFS paths starting at s, all vertices > s except return, direction: second vertex < last
    def dfs(s, v, path, seen):
        nonlocal cnt
        if len(path)==L:
            if s in a[v] and path[1]<path[-1]:
                cnt+=1
            return
        for w in a[v]:
            if w>s and w not in seen:
                seen.add(w); path.append(w)
                dfs(s,w,path,seen)
                path.pop(); seen.remove(w)
    for s in range(n):
        dfs(s,s,[s],{s})
    return cnt

def spectrum(n, edges, lmax=None):
    lmax=lmax or n
    return {L:cycle_count(n,edges,L) for L in range(3,lmax+1)}

def port_psets(n, edges, ports):
    a=adj(n,edges); out={}
    for i,j in [(0,1),(0,2),(1,2)]:
        s,t=ports[i],ports[j]; lens=set()
        def dfs(v,seen,d):
            if v==t:
                lens.add(d); return
            for w in a[v]:
                if w not in seen:
                    seen.add(w); dfs(w,seen,d+1); seen.remove(w)
        dfs(s,{s},0)
        out[f"{i}{j}"]=sorted(lens)
    return out

def contiguous(ps):
    return all(v==list(range(min(v),max(v)+1)) for v in ps.values() if v)

def graph6(n, edges):
    # standard graph6 for n<63; for n>=63 use ~ encoding
    bits=[]
    es=set()
    for u,v in edges: es.add((min(u,v),max(u,v)))
    for j in range(1,n):
        for i in range(j):
            bits.append(1 if (i,j) in es else 0)
    while len(bits)%6: bits.append(0)
    chars=[]
    if n<63:
        chars.append(chr(n+63))
    else:
        chars.append('~')
        for shift in (12,6,0):
            chars.append(chr(((n>>shift)&63)+63))
    for k in range(0,len(bits),6):
        v=0
        for b in bits[k:k+6]: v=v*2+b
        chars.append(chr(v+63))
    return ''.join(chars)

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def canonical(n, edges):
    """IR canonical form (own implementation) -> bytes key"""
    a=adj(n,edges)
    best=[None]
    def refine(colors):
        while True:
            keys=[(colors[v], tuple(sorted(colors[w] for w in a[v]))) for v in range(n)]
            uniq=sorted(set(keys))
            rank={k:i for i,k in enumerate(uniq)}
            new=[rank[k] for k in keys]
            if len(uniq)==len(set(colors)):
                return new
            colors=new
    def search(colors):
        colors=refine(colors)
        cells=defaultdict(list)
        for v,c in enumerate(colors): cells[c].append(v)
        if all(len(c)==1 for c in cells.values()):
            order=sorted(range(n), key=lambda v:colors[v])
            pos={v:i for i,v in enumerate(order)}
            key=tuple(sorted(tuple(sorted((pos[u],pos[v]))) for u,v in edges))
            if best[0] is None or key<best[0]: best[0]=key
            return
        # choose smallest non-singleton cell
        cell=min(((col,c) for col,c in cells.items() if len(c)>1), key=lambda t:(len(t[1]),t[0]))[1]
        for v in cell:
            nc=colors[:]; nc[v]=max(colors)+1
            search(nc)
    search([0]*n)
    return best[0]

def all_simple_cycles(n, edges):
    """list of cycles as vertex tuples (canonical direction/start)"""
    a=adj(n,edges); out=[]
    def dfs(s,v,path,seen):
        if len(path)>=3 and s in a[v] and path[1]<path[-1]:
            out.append(tuple(path))
        for w in a[v]:
            if w>s and w not in seen:
                seen.add(w); path.append(w); dfs(s,w,path,seen); path.pop(); seen.remove(w)
    for s in range(n):
        dfs(s,s,[s],{s})
    return out

def assemble(base_n, base_edges, assignment, gadgets):
    """assignment[slot]=(gadget_idx, port_perm tuple mapping base-edge-order ports)
    Base vertex v has incident edges sorted; k-th incident edge attaches to gadget port perm[k].
    Returns (n, edges)"""
    offsets=[]; tot=0
    for gi,_ in assignment:
        offsets.append(tot); tot+=gadgets[gi]['size']
    edges=[]
    for slot,(gi,perm) in enumerate(assignment):
        g=gadgets[gi]
        for u,v in g['edges']:
            edges.append((offsets[slot]+u, offsets[slot]+v))
    # incident edge index per endpoint
    inc=defaultdict(list)
    for ei,(u,v) in enumerate(base_edges):
        inc[u].append(ei); inc[v].append(ei)
    for ei,(u,v) in enumerate(base_edges):
        ends=[]
        for slot in (u,v):
            k=sorted(inc[slot]).index(ei)
            gi,perm=assignment[slot]
            port=gadgets[gi]['ports'][perm[k]]
            ends.append(offsets[slot]+port)
        edges.append(tuple(ends))
    return tot, edges
