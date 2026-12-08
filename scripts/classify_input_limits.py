#!/usr/bin/env python3
"""Classify explicit provider input-limit receipts as protocol failures, without new API calls."""
import csv
from run_openrouter import ROOT,LEDGER,FIELDS,input_limited,load,save

def main():
    ledger=list(csv.DictReader(LEDGER.open()))
    count=0
    for path in (ROOT/"predictions").glob("*/*/*.json"):
        r=load(path)
        if r.get("status")!="rejected" or r.get("cost_usd")!=0 or not input_limited(r.get("api_error_message")):
            continue
        track,split=path.parent.name.rsplit("-",1)
        matches=[x for x in ledger if (x["model"],x["track"],x["split"],x["tablet"])==(r["system"],track,split,r["id"])]
        assert matches and matches[-1]["status"]=="rejected" and matches[-1]["cost_usd"]=="0"
        r["original_status"]="rejected"
        r["status"]="input_rejected"
        r["note"]+=": explicit model/provider input limit"
        matches[-1]["status"]="input_rejected"
        save(path,r)
        count+=1
    if count:
        temp=LEDGER.with_suffix(".tmp")
        with temp.open("w",newline="") as f:
            w=csv.DictWriter(f,FIELDS,lineterminator="\n");w.writeheader();w.writerows(ledger)
        temp.replace(LEDGER)
    print("Classified explicit input limits:",count)

if __name__=="__main__":
    main()
