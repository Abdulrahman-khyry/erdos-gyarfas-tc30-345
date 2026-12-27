import itertools

def gadget_options(gadgets):
    """options: list of (gadget_idx, perm, size, pair_min[3], pair_max[3])
    perm[k]=port index attached to k-th incident base edge.
    For quotient cycle traversal at slot, entry/exit incident edges have positions
    p,q in slot's incident order; port pair = (perm[p], perm[q])."""
    opts=[]
    for gi,g in enumerate(gadgets):
        ps=g['psets']
        pair={}
        for (i,j) in [(0,1),(0,2),(1,2)]:
            v=ps[f"{i}{j}"]; pair[(i,j)]=(min(v),max(v)); pair[(j,i)]=(min(v),max(v))
        seen=set()
        for perm in itertools.permutations(range(3)):
            # pair mins/maxs indexed by incident-position pair
            pm=tuple(pair[(perm[p],perm[q])] for p,q in [(0,1),(0,2),(1,2)])
            if pm in seen: continue
            seen.add(pm)
            opts.append(dict(gi=gi, perm=list(perm), size=g['size'],
                             pmin=[x[0] for x in pm], pmax=[x[1] for x in pm],
                             source=g['source']))
    return opts

