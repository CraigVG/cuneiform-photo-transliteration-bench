#!/usr/bin/env python3
"""Derive the v1.2 screen from checkpointed two-tablet probes (no test labels)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPLETE = {"parsed", "refused", "unparseable", "input_rejected"}


def plan():
    probes = json.loads((ROOT/"results/probe-summary.json").read_text())
    decisions = []
    for probe in probes:
        model = probe["model"]
        directory = ROOT/"predictions"/model.replace("/", "--")/"main-dev"
        # On an already completed run, only the two fixed probe tablets count.
        prompts = json.loads((ROOT/"data/prompts/main.json").read_text())
        ids = [next(r["id"] for r in prompts if r["split"] == "dev" and r["tier"] == tier) for tier in ("A","B")]
        records = [json.loads(p.read_text()) for i in ids if (p := directory/f"{i}.json").exists()]
        eligible = len(records) == 2 and all(r["status"] in COMPLETE for r in records) and any(
            r["status"] == "parsed" and any(r.get("lines", {}).values()) for r in records)
        decisions.append(dict(model=model, dev_screen=eligible,
                              reason="At least one valid nonempty reading in two probes" if eligible else
                              "Neither probe returned a nonempty parseable reading; no demonstrated path to placement under the fixed protocol."))
    return dict(protocol="v1.2", route="OpenRouter", probe_models=decisions,
                dev_screen=[p["model"] for p in decisions if p["dev_screen"]], max_test_models=8)


if __name__ == "__main__":
    path = ROOT/"results/execution-plan.json"
    path.write_text(json.dumps(plan(), indent=2)+"\n")
    print(" ".join(plan()["dev_screen"]))
