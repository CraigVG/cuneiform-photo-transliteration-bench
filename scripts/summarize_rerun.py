#!/usr/bin/env python3
"""Make a compact machine-readable v1.2 release receipt from scored artifacts."""
import csv
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from update_leaderboard import report_rows, coverage_banner
from report_coverage import summary

ROOT = Path(__file__).resolve().parents[1]


def main():
    ledger = list(csv.DictReader((ROOT/"spend.csv").open()))
    spend = {route: Decimal(0) for route in ("OpenRouter","OpenAI direct","Gemini direct")}
    uncertain = Decimal(0)
    for row in ledger:
        if row["cost_usd"]:
            spend[row["route"]] += Decimal(row["cost_usd"])
        else:
            uncertain += Decimal(row["reserved_usd"])
    rows = report_rows()
    plan = json.loads((ROOT/"results/execution-plan.json").read_text())
    promotion = ROOT/"results/promotion.json"
    control = {split:json.loads((ROOT/"results"/f"control--genre-template--main-{split}.json").read_text())["metrics"]["sign_accuracy"] for split in ("dev","test")}
    receipt = {
        "route_spend_usd":{k:str(v) for k,v in spend.items()},
        "unresolved_reserved_usd":str(uncertain),
        "attempt_count":len(ledger), "attempt_status":dict(Counter(r["status"] for r in ledger)),
        "probe_models":len(plan["probe_models"]), "selected_dev_models":len(plan["dev_screen"]),
        "control_accuracy":control,
        "completed_dev": [r for r in rows if r["split"]=="dev"],
        "promoted":json.loads(promotion.read_text())["selected"] if promotion.exists() else [],
        "completed_test":[r for r in rows if r["split"]=="test"],
        "coverage": summary(),
        "banner": coverage_banner(rows),
    }
    path=ROOT/"results/v1_2_receipt.json"
    path.write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps({k:v for k,v in receipt.items() if k not in ("coverage","completed_dev","completed_test")},indent=2))
    for r in receipt["completed_test"][:5]:
        print(r["model"],r["sign_accuracy"],r["placement"])


if __name__=="__main__":
    main()
