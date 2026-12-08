#!/usr/bin/env python3
"""Rescore every stored result that names a prediction folder with the current scorer (no API calls).
Run metadata (model, run date, cost receipts, control template IDs) is kept; only scorer output changes."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    changed = []
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp) / "score.json"
        for path in sorted((ROOT / "results").glob("*.json")):
            ref = json.loads(path.read_text())
            if not isinstance(ref, dict) or "predictions" not in ref:
                continue
            subprocess.run([sys.executable, str(ROOT / "harness/bench.py"), "score", "--track", ref["track"], "--split", ref["split"],
                            "--pred", str(ROOT / ref["predictions"]), "--out", str(out)], check=True, stdout=subprocess.DEVNULL)
            new = json.loads(out.read_text())
            before = ref.get("metrics", {}).get("sign_accuracy")
            ref.update(new)
            path.write_text(json.dumps(ref, ensure_ascii=False, indent=2) + "\n")
            if before != new["metrics"]["sign_accuracy"]:
                changed.append((path.name, before, new["metrics"]["sign_accuracy"]))
    for name, a, b in changed:
        print(f"{name}: sign accuracy {a} -> {b}")
    print(f"Rescored; {len(changed)} sign-accuracy changes.")

if __name__ == "__main__":
    main()
