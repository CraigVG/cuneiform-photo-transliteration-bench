#!/usr/bin/env python3
"""Score an independently supplied complete prediction folder and attach leaderboard metadata."""
import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"harness"))
from common import load,save

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",required=True)
    p.add_argument("--provider",required=True)
    p.add_argument("--release-date",required=True,type=dt.date.fromisoformat)
    p.add_argument("--release-source",required=True)
    p.add_argument("--run-date",required=True,type=dt.date.fromisoformat)
    p.add_argument("--split",choices=["dev","test"],default="test")
    p.add_argument("--pred",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    pred=a.pred.resolve()
    relative=pred.relative_to(ROOT) # Must be a portable repository prediction path.
    assert relative.parts[0]=="predictions"
    expected={r["id"] for r in load(ROOT/"data/prompts/main.json") if r["split"]==a.split}
    if {r.stem for r in pred.glob("*.json")} != expected:
        p.error("prediction folder must have exactly one file per frozen split ID; explicit failed readings may be empty")
    subprocess.run([sys.executable,str(ROOT/"harness/bench.py"),"score","--track","main","--split",a.split,
                    "--pred",str(pred),"--out",str(a.out)],check=True)
    report=load(a.out)
    report.update(model=a.model,provider=a.provider,model_catalog_date=a.release_date.isoformat(),
                  release_date_kind="Submitter-supplied model release date",release_source=a.release_source,
                  run_date=a.run_date.isoformat(),predictions=relative.as_posix())
    save(a.out,report)

if __name__=="__main__":
    main()
