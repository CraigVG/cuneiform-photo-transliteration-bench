#!/usr/bin/env python3
"""Genre-only no-reading control. No photons or held-out answer keys enter the predictor."""
import collections
import subprocess
from functools import lru_cache
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness"))
from common import DATA, load, save
from scoring import score, metrics

CONTROL = "control/genre-template"
SLUG = "control--genre-template"


def template_predictions(rows, dev):
    """Choose a representative real dev text by cross-dev agreement within genre.

    For development predictions exclude the target from both the candidate and
    comparison pools. For test predictions use the full dev pool; no test gold.
    Genre is privileged metadata, not inferred from the pictures.
    """
    pools = collections.defaultdict(list)
    for row in rows:
        if row["split"] == "dev":
            pools[row["tier"]].append(row["id"])
    @lru_cache(maxsize=None)
    def pair(other, candidate):
        return score(dev[other]["lines"], dev[candidate]["lines"], collections.Counter())

    @lru_cache(maxsize=None)
    def representative(eligible):
        def agreement(candidate):
            counts = collections.Counter()
            for other in eligible:
                if other != candidate:
                    counts.update(pair(other, candidate))
            return metrics(counts)["sign_accuracy"] or 0
        return min(eligible, key=lambda i: (-agreement(i), i))

    predictions = {}
    templates = {}
    for row in rows:
        eligible = tuple(i for i in pools[row["tier"]] if i != row["id"])
        if len(eligible) < 2:
            raise ValueError("insufficient development examples")
        chosen = representative(eligible)
        predictions[row["id"]] = dev[chosen]["lines"]
        templates[row["id"]] = chosen
    return predictions, templates


def main():
    rows = load(DATA / "prompts/main.json")
    # The public release includes full labels; pass only the dev subset to prediction.
    dev_ids = {r["id"] for r in rows if r["split"] == "dev"}
    dev = {i: label for i, label in load(DATA / "keys/main.json").items() if i in dev_ids}
    assert set(dev) == {r["id"] for r in rows if r["split"] == "dev"}
    predictions, templates = template_predictions(rows, dev)
    for split in ("dev", "test"):
        dest = ROOT / "predictions" / SLUG / f"main-{split}"
        for row in rows:
            if row["split"] == split:
                save(dest / f'{row["id"]}.json', predictions[row["id"]])
        out = ROOT / "results" / f"{SLUG}--main-{split}.json"
        subprocess.run([sys.executable, str(ROOT/"harness/bench.py"), "score", "--track", "main",
                        "--split", split, "--pred", str(dest), "--out", str(out)],
                       check=True, stdout=subprocess.DEVNULL)
        report = load(out)
        report.update(model=CONTROL, provider="control", api="Local deterministic control",
                      predictions=str(dest.relative_to(ROOT)),
                      description="Genre-only medoid of development texts; leave-one-out on dev, no test gold, no images.",
                      template_ids={r["id"]:templates[r["id"]] for r in rows if r["split"]==split})
        save(out, report)
        print(split, report["metrics"]["sign_accuracy"], report["tablets"])


if __name__ == "__main__":
    main()
