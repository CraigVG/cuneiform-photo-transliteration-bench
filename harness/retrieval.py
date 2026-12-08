"""Rank independent partner records by within-line sign unigrams/bigrams."""
import collections
import math
from scoring import ABSTAIN, UNKNOWN, ratio, tokens

def features(lines,reference):
    freq=collections.Counter()
    for row in lines:
        seq=tokens(row,reference)
        ok=lambda s:s not in UNKNOWN and s!=ABSTAIN
        freq.update((t,) for t in seq if ok(t))
        freq.update((u,v) for u,v in zip(seq,seq[1:]) if ok(u) and ok(v))
    return freq

def ranks(gallery,queries,preds,controls=None):
    docs={k:features(v,True) for k,v in gallery.items()}
    df=collections.Counter(k for doc in docs.values() for k in doc)
    def vec(count):
        return {k:(1+math.log(v))*math.log1p((len(docs)+.5)/(df[k]+.5))*(2 if len(k)==2 else 1)
                for k,v in count.items() if k in df}
    def norm(v):return math.sqrt(sum(x*x for x in v.values()))
    vectors={k:vec(c) for k,c in docs.items()}
    norms={k:norm(v) for k,v in vectors.items()}
    def rank(pred,truth):
        v=vec(features([row for lines in pred.values() for row in lines],False))
        if not v:return [None]*len(truth)
        scores={k:sum(v[t]*w for t,w in doc.items() if t in v)/(norms[k] or 1) for k,doc in vectors.items()}
        # Conservative ties. Empty or no-overlap readings earn zero recall at any k.
        return [sum(s>=scores[k]-1e-12 for s in scores.values()) if scores[k]>0 else None for k in truth]
    results=[]
    for qid,targets in sorted(queries.items()):
        if not targets or set(targets)-docs.keys(): raise ValueError("invalid retrieval targets")
        alternatives=[q for q in sorted(queries) if q!=qid and not(set(queries[q]) & set(targets))]
        control=next((q for q in alternatives if q>qid),alternatives[0] if alternatives else None)
        if controls and qid in controls:
            control=controls[qid] if controls[qid] in preds else None
        correct=rank(preds.get(qid,{}),targets)
        wrong=rank(preds.get(control,{}),targets) if control else []
        results.append(dict(id=qid,rank=min((n for n in correct if n),default=None),target_ranks=correct,wrong_id=control,
                            wrong_rank=min((n for n in wrong if n),default=None),wrong_target_ranks=wrong))
    out=dict(queries=len(results),gallery=len(docs),controls=sum(bool(r["wrong_id"]) for r in results))
    for k in [1,5,10]:
        for field,n,key in [("rank",len(results),"recall"),("wrong_rank",out["controls"],"wrong_recall")]:
            target_field="target_ranks" if field=="rank" else "wrong_target_ranks"
            out[f"{key}_at_{k}"]=ratio(sum(sum((v or math.inf)<=k for v in r[target_field])/len(r[target_field]) for r in results if r[target_field]),n)
            out[key.replace("recall","hit")+f"_at_{k}"]=ratio(sum((r[field] or math.inf)<=k for r in results),n)
    return dict(summary=out,per_query=results)
