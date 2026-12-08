#!/usr/bin/env python3
"""Score all complete attempted OpenRouter cohorts using the frozen model catalog (no API calls)."""
from pathlib import Path

from run_openrouter import ROOT, load, save, score

def main():
    models={m["id"]:m for m in load(ROOT/"results/model-catalog.json")["models"]}
    n=0
    for p in sorted((ROOT/"predictions").glob("*/*")):
        files=sorted(p.glob("*.json"))
        if not files:
            continue
        model=load(files[0]).get("system")
        if model not in models:
            continue
        track,split=p.name.rsplit("-",1)
        report=score(models[model],track,split)
        if report is None:
            continue
        rejected=report["status"].get("rejected",0)
        unknown=report["status"].get("billing_unknown",0)
        qualified=not rejected and not unknown and not report["status"].get("pending",0)
        report["rank_eligible"]=qualified
        if not qualified:
            report["rank_exclusion"]="Infrastructure rejection or unresolved billing; attempted-cohort zero-filled metrics are diagnostic, not a model score."
        report["run_date"]=min(load(f).get("started_utc",report["run_date"])[:10] for f in files)
        out=ROOT/"results"/f"{p.parent.name}--{track}-{split}.json"
        save(out,report)
        n+=1
    print("Scored",n,"complete attempted cohorts; only complete cohorts with model responses or verified input limits qualify.")

if __name__=="__main__":
    main()
