#!/usr/bin/env python3
"""Explicit repair of exactly one zero-charge HTTP 404 at advertised endpoint rates."""
import argparse
import fcntl
import os
import subprocess
import sys
from decimal import Decimal as D
import requests
from run_openrouter import (ROOT, DATA, API, TOKENS, Budget, available_credit,
                            load, save, slug, call, score, now, pred_dir)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",required=True)
    p.add_argument("--tablet",required=True)
    p.add_argument("--split",choices=["dev","test"],required=True)
    p.add_argument("--budget",type=D,default=D("48"))
    a=p.parse_args()
    with (ROOT/".sweep.lock").open("w") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        old=load(pred_dir(a.model,"main",a.split)/(a.tablet+".json"))
        if old["status"]!="rejected" or old.get("note")!="HTTP 404" or old.get("cost_usd")!=0:
            raise ValueError("only a verified zero-charge 404 is eligible")
        row=next(r for r in load(DATA/"prompts/main.json") if r["id"]==a.tablet and r["split"]==a.split)
        response=requests.get(API+"/models",timeout=30);response.raise_for_status()
        model=next(m for m in response.json()["data"] if m["id"]==a.model)
        response=requests.get(API+"/models/"+a.model+"/endpoints",timeout=30);response.raise_for_status()
        endpoints=response.json()["data"]["endpoints"]
        if not endpoints:raise ValueError("No priced endpoints")
        layers=[model["pricing"]]+[e["pricing"] for e in endpoints]
        prices={k:str(max(D(str(x.get(k) or 0)) for x in layers)) for k in
                  ("prompt","completion","request","image","input_cache_read","input_cache_write","input_cache_write_1h","internal_reasoning")}
        model=dict(model,pricing=prices,context_length=max([model["context_length"]]+[e["context_length"] for e in endpoints if e.get("context_length")]))
        model["top_provider"]=dict(model["top_provider"] or {})
        model["top_provider"]["max_completion_tokens"]=max([model["top_provider"].get("max_completion_tokens") or TOKENS]+[e["max_completion_tokens"] for e in endpoints if e.get("max_completion_tokens")])
        snapshot=dict(model=a.model,tablet=a.tablet,split=a.split,date=now(),prices=prices,context_length=model["context_length"],max_completion_tokens=model["top_provider"]["max_completion_tokens"],source=API+"/models/"+a.model+"/endpoints")
        headers={"Authorization":"Bearer "+os.environ["OPENROUTER_API_KEY"]}
        budget=Budget(a.budget);budget.restrict_credit(available_credit(headers),headers)
        result=call(model,"main",a.split,row,budget,headers,retry_input_rejected=True)
        snapshot["outcome"]=result.get("status") if result else "budget_gate"
        save(ROOT/"results"/f"{slug(a.model)}-{a.tablet}-endpoint-repair.json",snapshot)
        report=score(model,"main",a.split)
        if a.split=="test" and report and all(k in {"parsed","refused","unparseable","input_rejected"} for k in report["status"]):
            decisions=load(ROOT/"results/test-decisions.json")
            for d in decisions:
                if d["model"]==a.model:d.update(status="complete",repair="zero-charge 404 endpoint retry")
            save(ROOT/"results/test-decisions.json",decisions)
        print(a.model,a.tablet,snapshot["outcome"],"metered",budget.spent,"unresolved",budget.uncertain)
    subprocess.run([sys.executable,str(ROOT/"scripts/update_leaderboard.py")],check=True)


if __name__=="__main__":
    main()
