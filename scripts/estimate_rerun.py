#!/usr/bin/env python3
"""Estimate a full version-consistent rerun from v1's actual dev receipts (offline)."""
import csv
import statistics
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
SERVED = {"ok", "empty", "invalid", "parsed", "refused", "unparseable"}


def main():
    selected = json.loads((ROOT/"results/sweep-selection.json").read_text())["selected"]
    catalog = {m["id"]:m for m in json.loads((ROOT/"results/model-catalog.json").read_text())["models"]}
    rows = json.loads((ROOT/"data/prompts/main.json").read_text())
    n = {split:sum(r["split"]==split for r in rows) for split in ("dev","test")}
    receipts = defaultdict(list)
    all_dev = []
    for row in csv.DictReader((ROOT/"spend.csv").open()):
        if row["track"]=="main" and row["status"] in SERVED and row["cost_usd"]!="":
            receipts[row["model"],row["split"]].append(row)
            if row["split"]=="dev":
                all_dev.append(row)
    # No successful dev receipt for at least one family. Use catalog pricing
    # with a pooled median for a rough estimate, not a claimed measurement.
    prompt = statistics.median([int(r["prompt_tokens"]) for r in all_dev if r["prompt_tokens"]])
    completion = statistics.median([int(r["completion_tokens"]) for r in all_dev if r["completion_tokens"]])
    images = statistics.mean([len(r["images"]) for r in rows if r["split"]=="dev"])
    estimates = []
    for mid in selected:
        dev = receipts[mid,"dev"]
        test = receipts[mid,"test"]
        if dev:
            rate = sum(D(r["cost_usd"]) for r in dev)/len(dev)
            basis = f"{len(dev)} dev receipts"
        else:
            p = catalog[mid]["pricing"]
            def price(k):
                return D(str(p.get(k) or 0))
            rate = D(str(prompt))*price("prompt")+D(str(completion))*(price("completion")+price("internal_reasoning"))+price("request")+D(str(images))*price("image")
            basis = "catalog proxy; no successful dev receipt"
        test_rate = sum(D(r["cost_usd"]) for r in test)/len(test) if test else rate
        test_basis = f"{len(test)} test receipts" if test else "dev estimate"
        estimates.append((mid, rate*n["dev"], test_rate*n["test"], basis, test_basis))
    dev_total = sum(row[1] for row in estimates)
    test_values = sorted(row[2] for row in estimates)
    k = 8
    low,high = sum(test_values[:k]),sum(test_values[-k:])
    # Test promotion is data-dependent; no v1 rank is used to select models.
    mid = sum(test_values)*D(k)/len(test_values)
    out = [
        "# Full rerun plan (parser 1.1)",
        "",
        "**Not authorized or executed.** All legacy cohorts are provisional. Funding and approval are required; no credit purchases or new full runs have been made.",
        "",
        f"- Main development: {len(selected)} pinned model IDs × {n['dev']} tablets = **{len(selected)*n['dev']:,}** model-item calls.",
        f"- Main test: top {k} by new complete development sign accuracy (ties by model ID) × {n['test']} tablets = **{k*n['test']:,}** calls.",
        f"- Total: **{len(selected)*n['dev']+k*n['test']:,}** model-item calls before infrastructure retries. The Hittite extension is separate and also provisional.",
        "",
        "## Estimated inference cost (USD)",
        "",
        f"Dev screen: **${dev_total:.2f}**. The promoted eight are unknown until the corrected dev screen. Depending on their identities, test cost ranges **${low:.2f}–${high:.2f}** under the estimated per-item rates (model-uniform reference scenario ${mid:.2f}).",
        f"Combined estimated spend: **${dev_total+low:.2f}–${dev_total+high:.2f}** (reference scenario ${dev_total+mid:.2f}). With a 50% contingency for variable output, price/routing changes and retries, plan **${(dev_total+low)*D('1.5'):.2f}–${(dev_total+high)*D('1.5'):.2f}** in available credit, plus the operational reserve. This is a planning estimate, not a hard provider charge bound.",
        "",
        "These estimates use the mean billed cost of successful historical dev responses, including empty/invalid answers, never zero-cost API rejections. For test estimates, use actual historical test response means if available, otherwise the dev rate. For an unsampled family, use the frozen catalog price times pooled dev token/image counts; routing may still be unavailable. Sample sizes vary, and reasoning/output charges can change. Recheck live prices and credits before dispatch. The runner's advertised-context reservation may require additional headroom; its existing hard cumulative cap is $47, so higher-cost runs require a separately approved staged budget rather than raising the cap silently.",
        "",
        "| Model | Dev estimate | Dev basis | Test estimate if promoted | Test basis |",
        "|---|---:|---|---:|---|",
    ]
    for mid,dev,test,basis,test_basis in estimates:
        out.append(f"| {mid} | ${dev:.2f} | {basis} | ${test:.2f} | {test_basis} |")
    out += [
        "",
        "## Execution and acceptance",
        "",
        "1. Obtain approved inference budget and sufficient account credit. Check balance via the credits API. Never dispatch if available credit is below $0.20. Confirm routing for all pinned model IDs and preserve deterministic model input-limit failures separately from infrastructure failures.",
        "2. In a separate fresh clone, retain the entire v1.0 snapshot in the release history. Move the historical predictions, attempts, results and spend ledger out of the run workspace (do not overwrite them); create fresh predictions, attempts and results directories (copy back only the non-metered `predictions/v0-smoke` fixture for offline verification). Retain the frozen corpus, prompt, split and image checksums. Do not mix v1.0 and v1.1 prediction records.",
        "3. Hydrate the main photos. Run the unit tests offline. Use exactly the 31 IDs above (repeated `--model ID`), `--dev-only` and the approved `--budget`. The default expanding model selection is not the fixed 31-model rerun. Check the live balance as rounds proceed; respect the existing cap and reserve the advertised upper bound. Use `--retry-rejected` only for zero-charge HTTP 402/429 retries; never retry ambiguous billed generations automatically.",
        "4. Generate the coverage CSV and inspect every dev cohort. Require all 45 frozen IDs per model to have a model response or a verified deterministic input limit. Do not promote from a partial screen; if routing remains unavailable, stop and document the exception before any change to the protocol.",
        "5. Select the highest eight from the complete corrected dev screen. Run the sweep again with those exact eight IDs, the same fresh workspace and cumulative budget, and `--max-test-models 8` (without `--dev-only`); existing complete dev checkpoints are reused. Require all 178 frozen test IDs for each promoted model. If the remaining credit or cap cannot accommodate all eight, retain partial results but keep the banner.",
        "6. Score and archive raw completions, receipt ledger, parsed predictions and parser-version metadata. Verify the offline release with `python3 -m unittest discover -s tests -v` and `python3 scripts/verify_release.py`. Generate the leaderboard and check that response statuses reconcile with coverage and spend. A valid empty answer remains parsed and scores zero. Do not remove the provisional banner until every required cohort is complete and comparable.",
        "7. Optional separately funded extension: rerun the 55 converted Hittite fragments using the same parser. Keep it separate from main-track model selection.",
        "",
        "Reproduce this estimate on the v1 release artifacts with `python3 scripts/estimate_rerun.py`. The current table does not establish reading ability or a new discovery.",
    ]
    (ROOT/"RERUN_PLAN.md").write_text("\n".join(out)+"\n")


if __name__=="__main__":
    main()
