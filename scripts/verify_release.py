#!/usr/bin/env python3
"""Verify frozen labels, per-item rights, billing ledger and all ranked predictions offline."""
import csv
import json
import subprocess
import sys
import tempfile
from collections import Counter,defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"harness"))
from common import digest, load, sha
from bench import PROMPT
from response_parser import parse_fields, PARSER_VERSION
from update_leaderboard import report_rows
from no_reading_control import template_predictions
from plan_rerun import plan

DATA=ROOT/"data"

def main():
    tracks={}
    rights=Counter()
    rows_prov={(r["track"],r["id"]):r for r in csv.DictReader((DATA/"provenance.csv").open())}
    for path in sorted((DATA/"prompts").glob("*.json")):
        track=path.stem
        rows=load(path)
        keys=load(DATA/"keys"/path.name)
        hashes=load(DATA/"hashes"/path.name)
        prov=load(DATA/"provenance"/path.name)
        assert len(rows)==len(keys)==len(hashes)==len(prov)
        assert {r["id"] for r in rows}==set(keys)==set(hashes)==set(prov)
        assert all(digest(v)==hashes[i] for i,v in keys.items())
        for r in rows:
            p=prov[r["id"]]
            assert p["photo_license"]=="CC0-1.0"
            assert len(r["images"])==len(p["photos"])
            rights[rows_prov[track,r["id"]]["text_license"]]+=1
        tracks[track]=dict(Counter(r["split"] for r in rows))
    retrieval=load(DATA/"keys/retrieval.json")
    assert {k:digest(v) for k,v in retrieval.items()}==load(DATA/"hashes/retrieval.json")
    known=Decimal(0); uncertain=Decimal(0); receipts=defaultdict(list)
    ledger=ROOT/"spend.csv"
    if ledger.exists():
        for r in csv.DictReader(ledger.open()):
            assert r["route"]=="OpenRouter"
            key=(r["model"],r["track"],r["split"],r["tablet"])
            receipts[key].append(r)
            if r["cost_usd"]:
                known+=Decimal(r["cost_usd"])
                assert Decimal(r["cost_usd"])<=Decimal(r["reserved_usd"])
            else:
                uncertain+=Decimal(r["reserved_usd"])
            assert known==Decimal(r["running_cost_usd"])
        assert known+uncertain<Decimal("48")
    observed=defaultdict(list)
    for p in list((ROOT/"predictions").glob("*/*/*.json"))+list((ROOT/"attempts").glob("*/*/*.json")):
        r=load(p)
        if not isinstance(r,dict) or "reserved_usd" not in r:continue
        track,split=p.parent.name.rsplit("-",1)
        assert r["status"]!="pending"
        assert r.get("route")=="OpenRouter"
        assert "raw_attempt" in r
        observed[r["system"],track,split,r["id"]].append((r["status"],None if r["cost_usd"] is None else Decimal(str(r["cost_usd"])),r.get("generation") or ""))
        assert r["prompt_hash"]==sha(PROMPT.encode())
        if "raw_attempt" in r:
            raw=load(ROOT/r["raw_attempt"])
            assert all(raw[k]==r[k] for k in ("id","system","input_hash","prompt_hash","started_utc"))
            assert raw["status"] in (r["status"],r.get("original_status"))
            assert raw.get("generation")==r.get("generation")
            assert "raw_response_text" in raw
            if r.get("parser_version")==PARSER_VERSION:
                fields=parse_fields(r.get("raw_output"),r.get("refusal"),r.get("finish_reason"))
                assert fields["status"]==r["parse_status"]
                assert all(r[k]==v for k,v in fields.items() if k!="status")
        prompt=next(x for x in load(DATA/"prompts"/(track+".json")) if x["id"]==r["id"])
        assert r["input_hash"]==digest(prompt["images"])
    assert observed.keys()==receipts.keys()
    for k,rr in receipts.items():
        expected=[(r["status"],Decimal(r["cost_usd"]) if r["cost_usd"] else None,r["generation"]) for r in rr]
        assert Counter(observed[k])==Counter(expected),k
    # The no-reading predictor cannot access test readings; verify its
    # template identities and exact predictions independently of score.
    prompts=load(DATA/"prompts/main.json")
    dev_ids={r["id"] for r in prompts if r["split"]=="dev"}
    dev={i:v for i,v in load(DATA/"keys/main.json").items() if i in dev_ids}
    baseline,templates=template_predictions(prompts,dev)
    for row in prompts:
        i=row["id"]
        assert baseline[i]==load(ROOT/"predictions/control--genre-template"/("main-"+row["split"])/(i+".json"))
        assert templates[i] in dev_ids and templates[i]!=i
    for split in ("dev","test"):
        control=load(ROOT/"results"/f"control--genre-template--main-{split}.json")
        assert control["template_ids"]=={r["id"]:templates[r["id"]] for r in prompts if r["split"]==split}
    assert plan()==load(ROOT/"results/execution-plan.json")
    boards=report_rows()
    promotion=ROOT/"results/promotion.json"
    if promotion.exists():
        screened=set(plan()["dev_screen"])
        eligible=[r for r in boards if r["split"]=="dev" and r["model"] in screened]
        expected=[dict(model=r["model"],dev_sign_accuracy=r["sign_accuracy"]) for r in eligible[:plan()["max_test_models"]]]
        assert expected==load(promotion)["selected"]
    for row in boards:
        if row["split"]=="test":
            assert row["beats_control"]==(row["sign_accuracy"]>row["control_accuracy"])
            if row["beats_control"]:
                assert any(r["split"]=="dev" and r["model"]==row["model"] for r in boards)

    scored=[load(path) for path in sorted((ROOT/"results").glob("*.json")) if "predictions" in load(path)]
    with tempfile.TemporaryDirectory() as temp:
        for ref in scored:
            out=Path(temp)/"score.json"
            subprocess.run([sys.executable,str(ROOT/"harness/bench.py"),"score","--track",ref["track"],"--split",ref["split"],
                            "--pred",str(ROOT/ref["predictions"]),"--out",str(out)],check=True,stdout=subprocess.DEVNULL)
            score=load(out)
            assert all(ref[k]==v for k,v in score.items()),ref["model"]
        # Independent minimal offline score even with no full runs yet.
        subprocess.run([sys.executable,str(ROOT/"harness/bench.py"),"score","--track","main","--split","dev","--ids","T17c733785d5c",
                        "--pred",str(ROOT/"predictions/v0-smoke")],check=True,stdout=subprocess.DEVNULL)
    print(json.dumps(dict(tracks=tracks,rights=dict(rights),receipts=sum(map(len,receipts.values())),metered_usd=str(known),
                          unresolved_upper_bound_usd=str(uncertain),verified_full_cohorts=len(boards),verified_score_reports=len(scored),placed_test_models=sum(r["split"]=="test" and bool(r["beats_control"]) for r in boards),
                          control_dev_accuracy=load(ROOT/"results/control--genre-template--main-dev.json")["metrics"]["sign_accuracy"],
                          control_test_accuracy=load(ROOT/"results/control--genre-template--main-test.json")["metrics"]["sign_accuracy"],smoke="pass"),indent=2))

if __name__=="__main__":
    main()
