> Historical v1.1 planning estimate (before the approved focused v1.2 screen). See the current README and execution plan for actual v1.2 coverage.

# Full rerun plan (parser 1.1)

**Not authorized or executed.** All legacy cohorts are provisional. Funding and approval are required; no credit purchases or new full runs have been made.

- Main development: 31 pinned model IDs × 45 tablets = **1,395** model-item calls.
- Main test: top 8 by new complete development sign accuracy (ties by model ID) × 178 tablets = **1,424** calls.
- Total: **2,819** model-item calls before infrastructure retries. The Hittite extension is separate and also provisional.

## Estimated inference cost (USD)

Dev screen: **$24.66**. The promoted eight are unknown until the corrected dev screen. Depending on their identities, test cost ranges **$1.66–$68.58** under the estimated per-item rates (model-uniform reference scenario $25.24).
Combined estimated spend: **$26.31–$93.23** (reference scenario $49.89). With a 50% contingency for variable output, price/routing changes and retries, plan **$39.47–$139.85** in available credit, plus the operational reserve. This is a planning estimate, not a hard provider charge bound.

These estimates use the mean billed cost of successful historical dev responses, including empty/invalid answers, never zero-cost API rejections. For test estimates, use actual historical test response means if available, otherwise the dev rate. For an unsampled family, use the frozen catalog price times pooled dev token/image counts; routing may still be unavailable. Sample sizes vary, and reasoning/output charges can change. Recheck live prices and credits before dispatch. The runner's advertised-context reservation may require additional headroom; its existing hard cumulative cap is $47, so higher-cost runs require a separately approved staged budget rather than raising the cap silently.

| Model | Dev estimate | Dev basis | Test estimate if promoted | Test basis |
|---|---:|---|---:|---|
| openai/gpt-6.2-astra | $3.36 | 7 dev receipts | $13.28 | dev estimate |
| openai/gpt-6.2-sol | $1.10 | 17 dev receipts | $4.35 | dev estimate |
| openai/gpt-6.1-terra | $0.44 | 18 dev receipts | $1.73 | dev estimate |
| anthropic/claude-fable-5.2 | $2.92 | 6 dev receipts | $11.54 | dev estimate |
| anthropic/claude-opus-5.5 | $1.54 | 9 dev receipts | $6.10 | dev estimate |
| anthropic/claude-sonnet-5.5 | $0.69 | 10 dev receipts | $2.72 | dev estimate |
| anthropic/claude-haiku-5.5 | $0.04 | 45 dev receipts | $0.24 | 178 test receipts |
| google/gemini-4-carbon | $2.09 | 7 dev receipts | $8.28 | dev estimate |
| google/gemini-4-neon | $1.60 | 9 dev receipts | $6.32 | dev estimate |
| google/gemini-4-hydrogen | $0.79 | 12 dev receipts | $3.14 | dev estimate |
| google/gemini-3.8-flash | $0.41 | 45 dev receipts | $1.65 | 2 test receipts |
| x-ai/grok-4.7 | $2.12 | 13 dev receipts | $8.37 | dev estimate |
| qwen/qwen4-max | $0.47 | 11 dev receipts | $1.86 | dev estimate |
| qwen/qwen3-vl-235b-a22b-instruct | $0.04 | 45 dev receipts | $0.19 | 177 test receipts |
| qwen/qwen4-35b-a3b | $0.03 | 45 dev receipts | $0.13 | 178 test receipts |
| meta-llama/llama-4-maverick | $0.09 | 45 dev receipts | $0.36 | 177 test receipts |
| meta-llama/llama-4-scout | $0.02 | 45 dev receipts | $0.08 | 177 test receipts |
| mistralai/mistral-large-4-0 | $0.30 | 45 dev receipts | $1.32 | 2 test receipts |
| mistralai/pixtral-large-2502 | $0.40 | 9 dev receipts | $1.56 | dev estimate |
| meta/muse-wonder | $2.61 | 13 dev receipts | $10.33 | dev estimate |
| meta/muse-spark-open | $0.55 | 16 dev receipts | $2.18 | dev estimate |
| z-ai/glm-5.4 | $0.69 | 13 dev receipts | $2.72 | dev estimate |
| moonshotai/kimi-k3.1-pro | $0.68 | 9 dev receipts | $2.70 | dev estimate |
| minimax/minimax-m4 | $0.47 | 15 dev receipts | $1.86 | dev estimate |
| stepfun/step-5 | $0.34 | 16 dev receipts | $1.33 | dev estimate |
| xiaomi/mimo-v2.6-pro | $0.14 | 20 dev receipts | $0.57 | dev estimate |
| nvidia/nemotron-3.5-super-vl | $0.07 | 45 dev receipts | $0.30 | 177 test receipts |
| deepseek/deepseek-v4.1-flash-1017 | $0.02 | catalog proxy; no successful dev receipt | $0.08 | dev estimate |
| cohere/command-a-plus | $0.21 | 21 dev receipts | $0.82 | dev estimate |
| tencent/hy4 | $0.36 | 15 dev receipts | $1.41 | dev estimate |
| thinkingmachines/inkling-2-small | $0.07 | 45 dev receipts | $0.26 | dev estimate |

## Execution and acceptance

1. Obtain approved inference budget and sufficient account credit. Check balance via the credits API. Never dispatch if available credit is below $0.20. Confirm routing for all pinned model IDs and preserve deterministic model input-limit failures separately from infrastructure failures.
2. In a separate fresh clone, retain the entire v1.0 snapshot in the release history. Move the historical predictions, attempts, results and spend ledger out of the run workspace (do not overwrite them); create fresh predictions, attempts and results directories (copy back only the non-metered `predictions/v0-smoke` fixture for offline verification). Retain the frozen corpus, prompt, split and image checksums. Do not mix v1.0 and v1.1 prediction records.
3. Hydrate the main photos. Run the unit tests offline. Use exactly the 31 IDs above (repeated `--model ID`), `--dev-only` and the approved `--budget`. The default expanding model selection is not the fixed 31-model rerun. Check the live balance as rounds proceed; respect the existing cap and reserve the advertised upper bound. Use `--retry-rejected` only for zero-charge HTTP 402/429 retries; never retry ambiguous billed generations automatically.
4. Generate the coverage CSV and inspect every dev cohort. Require all 45 frozen IDs per model to have a model response or a verified deterministic input limit. Do not promote from a partial screen; if routing remains unavailable, stop and document the exception before any change to the protocol.
5. Select the highest eight from the complete corrected dev screen. Run the sweep again with those exact eight IDs, the same fresh workspace and cumulative budget, and `--max-test-models 8` (without `--dev-only`); existing complete dev checkpoints are reused. Require all 178 frozen test IDs for each promoted model. If the remaining credit or cap cannot accommodate all eight, retain partial results but keep the banner.
6. Score and archive raw completions, receipt ledger, parsed predictions and parser-version metadata. Verify the offline release with `python3 -m unittest discover -s tests -v` and `python3 scripts/verify_release.py`. Generate the leaderboard and check that response statuses reconcile with coverage and spend. A valid empty answer remains parsed and scores zero. Do not remove the provisional banner until every required cohort is complete and comparable.
7. Optional separately funded extension: rerun the 55 converted Hittite fragments using the same parser. Keep it separate from main-track model selection.

Reproduce this estimate on the v1 release artifacts with `python3 scripts/estimate_rerun.py`. The current table does not establish reading ability or a new discovery.
