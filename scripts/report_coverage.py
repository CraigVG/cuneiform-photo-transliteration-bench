#!/usr/bin/env python3
"""Report attempted cohorts and infrastructure failures separately from reading rankings."""
import collections
import csv
import json
from pathlib import Path
from decimal import Decimal

ROOT=Path(__file__).resolve().parents[1]

def summary():
    groups=[]
    for directory in sorted((ROOT/"predictions").glob("*/*")):
        if not directory.is_dir():
            continue
        track,split=directory.name.rsplit("-",1)
        prompts=json.loads((ROOT/"data/prompts"/f"{track}.json").read_text())
        expected={x["id"] for x in prompts if split=="all" or x["split"]==split}
        recs=[json.loads(f.read_text()) for f in directory.glob("*.json")]
        if not recs or "system" not in recs[0]:
            continue
        statuses=collections.Counter(x["status"] for x in recs)
        notes=collections.Counter(x.get("note") for x in recs if x["status"]=="rejected")
        served=sum(statuses[k] for k in ("ok","empty","invalid"))
        groups.append(dict(model=recs[0]["system"],track=track,split=split,expected=len(expected),
            attempted=len(recs),model_responses=served,ok=statuses["ok"],empty=statuses["empty"],
            malformed_or_refusal=statuses["invalid"],input_rejected=statuses["input_rejected"],insufficient_credit=notes["HTTP 402"],
            other_api_rejection=statuses["rejected"]-notes["HTTP 402"],
            billing_unknown=statuses["billing_unknown"],pending=statuses["pending"],missing=len(expected)-len(recs),
            rank_eligible=(served+statuses["input_rejected"]==len(expected)),metered_usd=str(sum((Decimal(str(x["cost_usd"])) for x in recs if x.get("cost_usd") is not None), Decimal(0)))))
    return groups

def main():
    groups=summary()
    if not groups:
        return
    path=ROOT/"results"/"attempt_coverage.csv"
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(groups[0]),lineterminator="\n");w.writeheader();w.writerows(groups)
    print("cohorts attempted",len(groups),"rank eligible",sum(x["rank_eligible"] for x in groups))

if __name__=="__main__":
    main()
