#!/usr/bin/env python3
"""Report response parsing and infrastructure failures separately from reading scores."""
import collections
import csv
import json
import sys
from pathlib import Path
from decimal import Decimal

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"harness"))
from response_parser import PARSER_VERSION, UNICODE_SIGN, parse_response

SERVED={"ok","empty","invalid","parsed","refused","unparseable"}


def parse_summary(records):
    """Audit retained legacy raw text without changing old prediction/score files.

    Legacy OK/empty proves the old parser accepted JSON (empty is a valid
    abstention). Invalid without raw text cannot distinguish refusal vs syntax.
    Rates use all model responses as denominator; unknowns make them lower bounds.
    """
    counts=collections.Counter()
    for r in records:
        status=r.get("status")
        if status not in SERVED:
            continue
        counts["model_responses"]+=1
        has_raw="raw_output" in r
        counts["raw_retained"]+=has_raw
        if r.get("parser_version")==PARSER_VERSION:
            parsed_status=status
            lines=r.get("lines",{})
            unicode_signs=r.get("unicode_signs",False)
        elif has_raw:
            result=parse_response(r["raw_output"],r.get("refusal"),r.get("finish_reason"))
            parsed_status, lines, unicode_signs=result.status,result.lines,result.unicode_signs
            counts["legacy_invalid_recovered"]+=status=="invalid" and parsed_status=="parsed" and any(lines.values())
        elif status in ("ok","empty"):
            parsed_status="parsed"
            lines=r.get("lines",{})
            unicode_signs=any(UNICODE_SIGN.search(s) for face in lines.values() for s in face)
        elif status in ("parsed","refused","unparseable"):
            parsed_status=status
            lines=r.get("lines",{})
            unicode_signs=r.get("unicode_signs",False)
        else:
            parsed_status="legacy_unknown"
            lines={}
            unicode_signs=False
        counts[parsed_status]+=1
        counts["parsed_empty"]+=parsed_status=="parsed" and not any(lines.values())
        counts["unicode_signs"]+=unicode_signs
    n=counts["model_responses"]
    return {k:counts[k] for k in ("model_responses","parsed","parsed_empty","refused","unparseable",
            "legacy_unknown","raw_retained","unicode_signs","legacy_invalid_recovered")} | {
            rate:counts[k]/n if n else None for rate,k in (("parse_rate","parsed"),
                ("refusal_rate","refused"),("unparseable_rate","unparseable"),
                ("unknown_rate","legacy_unknown"))}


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
        parsing=parse_summary(recs)
        eligible=parsing["model_responses"]+statuses["input_rejected"]==len(expected)
        legacy=any(x.get("parser_version")!=PARSER_VERSION for x in recs if x["status"] in SERVED)
        groups.append(dict(model=recs[0]["system"],track=track,split=split,expected=len(expected),
            attempted=len(recs),**parsing,ok=statuses["ok"],empty=statuses["empty"],
            malformed_or_refusal=statuses["invalid"],input_rejected=statuses["input_rejected"],insufficient_credit=notes["HTTP 402"],
            other_api_rejection=statuses["rejected"]-notes["HTTP 402"],
            billing_unknown=statuses["billing_unknown"],pending=statuses["pending"],missing=len(expected)-len(recs),
            rank_eligible=eligible,rerun_needed=legacy or not eligible,
            metered_usd=str(sum((Decimal(str(x["cost_usd"])) for x in recs if x.get("cost_usd") is not None), Decimal(0)))))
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
