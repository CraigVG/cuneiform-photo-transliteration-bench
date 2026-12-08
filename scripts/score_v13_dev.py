#!/usr/bin/env python3
"""Score native-crop DEV experiment with a paired same-genre wrong-tablet null.
Do not touch original predictions, reports, keys, test leaderboard or spend.csv.
"""
from collections import Counter
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"harness"))
from bench import read_prediction
from common import load,save,digest,sha
from scoring import index,score,metrics,SCORER_VERSION
from wrong_tablet import wrong_tablet,paired_change
from run_v13_dev import prompt,MODELS
DATA=ROOT/"data";OUT=ROOT/"v1.3-dev"
BASE={"fable":"anthropic--claude-fable-5.2","sol":"openai--gpt-6.2-sol","maverick":"meta-llama--llama-4-maverick","carbon":"google--gemini-4-carbon"}
TERMINAL={"parsed","ok","unparseable","refused","invalid","input_rejected"}
def main():
    rows={r["id"]:r for r in load(DATA/"prompts/main.json") if r["split"]=="dev"}
    native={r["id"]:r for r in load(DATA/"v1.3-dev/inputs.json")}
    assert len(rows)==45 and set(rows)==set(native)
    key=load(DATA/"keys/main.json");ref={i:key[i]["lines"] for i in rows};df=index(k["lines"] for k in key.values())
    prov=load(DATA/"provenance/main.json");genre={i:prov[i]["genre"] for i in rows}
    groups=Counter(genre.values())
    assert min(groups.values())>=2
    out={}
    for alias,slug in BASE.items():
        before_path=ROOT/"predictions"/slug/"main-dev"
        old_receipts={i:read_prediction(before_path/(i+".json"),r) for i,r in rows.items()}
        before={i:r[0] for i,r in old_receipts.items()}
        all_old=wrong_tablet(ref,before,genre,df)
        score_old=load(ROOT/"results"/(slug+"--main-dev.json"))["metrics"]["sign_accuracy"]
        assert abs(score_old-all_old["own"])<1e-10
        paths=OUT/alias/"predictions"
        receipts={p.stem:load(p) for p in paths.glob("*.json")}
        assert set(receipts)<=set(rows)
        for i,r in receipts.items():
            assert r["input_hash"]==digest(native[i]["images"]) and r["prompt_hash"]==sha(prompt(native[i]).encode())
            assert r["status"]!="pending"
        complete=[i for i,r in receipts.items() if r["status"] in TERMINAL]
        n=len(complete)
        r=dict(model=MODELS[alias][1],route=MODELS[alias][0],expected=len(rows),attempted=len(receipts),
               scored=n,status=dict(Counter(r["status"] for r in receipts.values())),
               spent=sum(r["cost_usd"] or 0 for r in receipts.values()),
               uncertain_reserved=sum(r["reserved_usd"] for r in receipts.values() if r["cost_usd"] is None),
               old=all_old,old_status=dict(Counter(r[2] for r in old_receipts.values())),
               finish_reason=dict(Counter(r.get("finish_reason") for r in receipts.values() if r.get("finish_reason"))))
        # Restricted comparisons on an incomplete cohort are descriptive, never
        # promoted; drop singleton strata rather than accidentally self-pair.
        counts=Counter(genre[i] for i in complete)
        ids=sorted(i for i in complete if counts[genre[i]]>=2)
        if ids:
            rf={i:ref[i] for i in ids};g={i:genre[i] for i in ids}
            after={i:read_prediction(paths/(i+".json"),native[i])[0] for i in ids}
            r["new"]=wrong_tablet(rf,after,g,df)
            r["paired_old"]=all_old if len(ids)==45 else wrong_tablet(rf,{i:before[i] for i in ids},g,df)
            r["paired_change"]=paired_change(r["paired_old"],r["new"])
            r["paired_n"]=len(ids)
            c=Counter()
            for i in ids:c.update(score(rf[i],after[i],df))
            r["native_metrics"]=metrics(c)
        out[alias]=r
        print(alias,n,r["spent"],None if "new" not in r else (r["paired_old"]["own"],r["new"]["own"],r["paired_old"]["gap"],r["new"]["gap"]),flush=True)
    # The no-reading control remains as a context value, not a v1.3 inference result.
    prior=ROOT/"predictions/control--genre-template/main-dev"
    pred={i:read_prediction(prior/(i+".json"),r)[0] for i,r in rows.items()}
    control=wrong_tablet(ref,pred,genre,df)
    save(OUT/"scores.json",dict(scorer=SCORER_VERSION,split="dev",n=45,control=control,models=out))
if __name__=="__main__":main()
