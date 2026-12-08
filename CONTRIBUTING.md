# Submitting results

Create a pull request with predictions in `predictions/<model>/main-test/` (and optionally `main-dev/`). One JSON file per frozen ID, using the face-array schema specified in README. Include a run statement with the model/version, dated source, prompt, provider, parameters, training overlap, whether tools or outside information were used, and cost/latency receipts if available. Don't include credentials or reference text copied into predictions.

Maintainers will score the complete frozen cohort offline and attach model, provider, run date, model release/catalog date, and prediction-folder metadata to the score JSON. For example:
```sh
python3 scripts/score_submission.py --model my-model --provider my-org \
  --release-date 2026-12-01 --release-source 'https://example.org/model-card' \
  --run-date 2026-12-08 --split test --pred predictions/my-model/main-test \
  --out results/my-model--main-test.json
python3 scripts/update_leaderboard.py
```
This regenerates README and CSV. The ranked table is only for a complete frozen cohort under the image-only protocol. Refusals and invalid outputs are retained as empty readings. Submit separate reports for runs with additional information or different cohorts.

For OpenRouter additions, run `python3 scripts/run_openrouter.py --list`, then pass the exact ID via `--model`. Existing completed predictions are reused, not paid for twice. Never put a key in Git or logs. The cumulative spend cap and receipt ledger apply to paid requests only.
