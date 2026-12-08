"""Exact same-catalogue-genre wrong-tablet micro accuracy and paired bootstrap.

Every target gold contributes its own matched/aligned-column counts and the
mean of those counts against every *other* prediction in the same genre.
This weights gold tablets equally before the micro denominator is applied,
even when genres differ in sample size. The CI conditions on the fixed null
prediction pool and resamples gold tablets within each genre.
"""
from collections import defaultdict
import random
from scoring import score

def _rate(pairs):
    m=sum(p[0] for p in pairs); c=sum(p[1] for p in pairs)
    return m/c if c else 0.

def _ci(draws):
    s=sorted(draws);n=len(s)
    return [s[int(.025*n)],s[min(n-1,int(.975*n))]]

def wrong_tablet(refs,preds,genres,df,bootstrap=5000,seed=92):
    if set(refs)!=set(preds) or set(refs)!=set(genres):raise ValueError("IDs differ")
    groups=defaultdict(list)
    for i in sorted(refs):groups[genres[i]].append(i)
    if any(len(g)<2 for g in groups.values()):raise ValueError("Need at least two tablets per genre")
    def counts(i,j):
        c=score(refs[i],preds[j],df)
        return [c["matched"],c["columns"]]
    own={i:counts(i,i) for i in sorted(refs)}
    wrong={}
    for g in groups.values():
        for i in g:
            pairs=[counts(i,j) for j in g if j!=i]
            wrong[i]=[sum(p[k] for p in pairs)/len(pairs) for k in (0,1)]
    def rates(ids):return _rate([own[i] for i in ids]),_rate([wrong[i] for i in ids])
    a,b=rates(sorted(refs));rng=random.Random(seed)
    diffs=[]
    for _ in range(bootstrap):
        ids=[rng.choice(g) for g in groups.values() for j in g]
        x,y=rates(ids);diffs.append(x-y)
    return dict(own=a,wrong=b,gap=a-b,gap_ci95=_ci(diffs),bootstrap=bootstrap,seed=seed,
                genre_sizes={k:len(v) for k,v in groups.items()},
                wrong_pairs=sum(len(g)*(len(g)-1) for g in groups.values()),
                per_tablet={i:dict(genre=genres[i],own=own[i],wrong=wrong[i]) for i in sorted(refs)})

def paired_change(before,after,bootstrap=5000,seed=92):
    a,b=before["per_tablet"],after["per_tablet"]
    if set(a)!=set(b):raise ValueError("Paired changes need the same IDs")
    groups=defaultdict(list)
    for i in sorted(a):
        if a[i]["genre"]!=b[i]["genre"]:raise ValueError("Paired genre mismatch")
        groups[a[i]["genre"]].append(i)
    def difference(ids):
        own=_rate([b[i]["own"] for i in ids])-_rate([a[i]["own"] for i in ids])
        wrong=_rate([b[i]["wrong"] for i in ids])-_rate([a[i]["wrong"] for i in ids])
        return own,own-wrong
    own,gap=difference(sorted(a));xs=[];ys=[];rng=random.Random(seed)
    for _ in range(bootstrap):
        ids=[rng.choice(g) for g in groups.values() for j in g]
        x,y=difference(ids);xs.append(x);ys.append(y)
    return dict(own_change=own,gap_change=gap,own_change_ci95=_ci(xs),gap_change_ci95=_ci(ys))
