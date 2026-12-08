# Cuneiform Photo Transliteration Benchmark

Read photographs of ancient cuneiform tablets into ordered, physical-line ATF transliterations. This benchmark measures end-to-end reading agreement with scholarly editions and explores whether the readings help identify related texts.

**Release 1.0** · [Evaluation design](DESIGN.md) · [Data licenses](LICENSES.md) · [Prior art](PRIOR_ART.md) · [Cite](CITATION.cff)

## Leaderboard

> **Provisional (2026-12-08): do not cite these scores yet.** Most low scores below come from our answer parser rejecting model output (for example 171 of 178 Claude Haiku answers and all Nemotron answers were scored as empty), not from the models' reading. The frontier models were not run because the API account ran out of credit. A fixed parser and a complete rerun will replace this table.

Ranked by micro-averaged aligned sign accuracy (higher is better). Model prediction files, scores and metered charges are retained for reproducibility. Dev and test are never mixed; failed readings score zero. Non-ok counts include empty, malformed and refused model responses and confirmed input-limit failures. Verified deterministic model/provider input limits count as zero on the frozen item; funding, routing and unresolved transport errors are recorded but exclude a cohort from ranked comparison. See [attempt coverage](results/attempt_coverage.csv). All metrics are defined in [the design](DESIGN.md). This is end-to-end protocol accuracy: failure to produce the requested JSON is penalized, so it is not a pure sign-recognition score. The [spend ledger](spend.csv) retains every attempt.

<!-- LEADERBOARD:START -->

OpenRouter attempts: 31 development cohorts (9 rank eligible); 8 test cohorts (4 rank eligible). See [coverage](results/attempt_coverage.csv) for failed or unfinished API attempts.

### Main-track test (178 tablets)

| Model | Provider | Release/catalog date¹ | Run date (UTC) | Sign accuracy ↑ | Line SER ↓ | Mean line SER ↓ | Numeral accuracy ↑ | Abst. P/R | Searchable lines ↑ | Ur III ↑ | OB ↑ | Damaged ↑ | USD/tablet | s/tablet | n | Non-ok |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [meta-llama/llama-4-maverick](results/meta-llama--llama-4-maverick--main-test.json) | meta-llama | 2025-04-05 | 2026-12-08 | 1.27% | 128.28% | 108.98% | 9.10% | 3.20% / 11.31% | 0.34% | 2.96% | 0.75% | 0.50% | $0.00200 | 9.5 | 178 | 28 |
| [anthropic/claude-haiku-5.5](results/anthropic--claude-haiku-5.5--main-test.json) | anthropic | 2026-10-07 | 2026-12-08 | 0.00% | 100.33% | 100.26% | 0.00% | 1.49% / 0.37% | 0.00% | 0.00% | 0.00% | 0.00% | $0.00136 | 5.0 | 178 | 171 |
| [qwen/qwen3-vl-235b-a22b-instruct](results/qwen--qwen3-vl-235b-a22b-instruct--main-test.json) | qwen | 2025-09-23 | 2026-12-08 | 0.00% | 100.92% | 100.52% | 0.00% | 0.86% / 0.37% | 0.00% | 0.00% | 0.00% | 0.00% | $0.00108 | 3.9 | 178 | 167 |
| [qwen/qwen4-35b-a3b](results/qwen--qwen4-35b-a3b--main-test.json) | qwen | 2026-12-04 | 2026-12-08 | 0.00% | 106.88% | 107.14% | 0.00% | 3.35% / 29.01% | 0.00% | 0.00% | 0.00% | 0.00% | $0.00074 | 8.6 | 178 | 13 |

### Development screen (45 tablets; not a held-out ranking)

| Model | Provider | Release/catalog date¹ | Run date (UTC) | Sign accuracy ↑ | Line SER ↓ | Mean line SER ↓ | Numeral accuracy ↑ | Abst. P/R | Searchable lines ↑ | Ur III ↑ | OB ↑ | Damaged ↑ | USD/tablet | s/tablet | n | Non-ok |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [meta-llama/llama-4-maverick](results/meta-llama--llama-4-maverick--main-dev.json) | meta-llama | 2025-04-05 | 2026-12-08 | 1.72% | 122.32% | 103.88% | 10.98% | 3.46% / 3.54% | 0.58% | 3.57% | 0.56% | 1.75% | $0.00205 | 10.0 | 45 | 9 |
| [meta-llama/llama-4-scout](results/meta-llama--llama-4-scout--main-dev.json) | meta-llama | 2025-04-05 | 2026-12-08 | 0.77% | 108.74% | 105.41% | 0.58% | 7.84% / 38.19% | 0.00% | 1.66% | 0.50% | 0.00% | $0.00049 | 7.3 | 45 | 4 |
| [google/gemini-3.8-flash](results/google--gemini-3.8-flash--main-dev.json) | google | 2026-09-02 | 2026-12-08 | 0.23% | 100.00% | 99.98% | 4.62% | 0.00% / 0.00% | 0.00% | 0.85% | 0.00% | 0.00% | $0.00906 | 17.0 | 45 | 44 |
| [anthropic/claude-haiku-5.5](results/anthropic--claude-haiku-5.5--main-dev.json) | anthropic | 2026-10-07 | 2026-12-08 | 0.00% | 100.33% | 100.05% | 0.00% | 0.00% / 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | $0.00097 | 5.0 | 45 | 43 |
| [mistralai/mistral-large-4-0](results/mistralai--mistral-large-4-0--main-dev.json) | mistralai | 2026-10-06 | 2026-12-08 | 0.00% | 100.00% | 100.00% | 0.00% | — / 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | $0.00674 | 27.6 | 45 | 45 |
| [nvidia/nemotron-3.5-super-vl](results/nvidia--nemotron-3.5-super-vl--main-dev.json) | nvidia | 2026-10-15 | 2026-12-08 | 0.00% | 100.00% | 100.00% | 0.00% | — / 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | $0.00155 | 9.7 | 45 | 45 |
| [qwen/qwen3-vl-235b-a22b-instruct](results/qwen--qwen3-vl-235b-a22b-instruct--main-dev.json) | qwen | 2025-09-23 | 2026-12-08 | 0.00% | 100.72% | 100.72% | 0.00% | 0.00% / 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | $0.00098 | 2.6 | 45 | 44 |
| [qwen/qwen4-35b-a3b](results/qwen--qwen4-35b-a3b--main-dev.json) | qwen | 2026-12-04 | 2026-12-08 | 0.00% | 112.44% | 113.74% | 0.00% | 3.72% / 44.09% | 0.00% | 0.00% | 0.00% | 0.00% | $0.00071 | 7.7 | 45 | 1 |
| [thinkingmachines/inkling-2-small](results/thinkingmachines--inkling-2-small--main-dev.json) | thinkingmachines | 2026-11-09 | 2026-12-08 | 0.00% | 100.00% | 100.00% | 0.00% | — / 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | $0.00148 | 13.3 | 45 | 45 |

<!-- LEADERBOARD:END -->

¹ OpenRouter's catalog creation date is the consistently available dated model identifier; it is a release/listing-date proxy, not a claim of the exact first vendor release. For independent submissions, use the documented provider release date. The provider column names the model family; our requests were routed via OpenRouter. See the [catalog snapshot](results/model-catalog.json). The initial sweep records parsed lines plus response status, not verbatim failed completions.

Historical separate-cohort context: Claude Fable 5.2 achieved 14.0% on five pilot tablets and 8.6% on a 55-tablet held-out sample. Neither cohort qualifies for this leaderboard.

## Data and task

| Main-track genre | Dev | Test | Total |
| --- | ---: | ---: | ---: |
| Ur III administration | 20 | 80 | 100 |
| Old Babylonian letters/legal | 20 | 80 | 100 |
| Damaged literary/lexical | 5 | 18 | 23 |
| **Total** | **45** | **178** | **223** |

An additional Hittite track has 55 fragments with scholarly AO XML converted to ATF-style lines (11 dev, 44 test). Retrieval tracks test 60 opposite-face queries, two overlapping-manuscript queries, and one documented physical join against a gallery with wrong-tablet controls. The join case is a feasibility test, not a robust ranking.

Gold readings are public, so even the held-out test may be contaminated by pretraining. Some museum captions identify objects. Do not provide IDs, gold, provenance, archive searches or other external information to models. The frozen split prevents direct dev/test duplication but does not establish training independence. Publication and photo provenance are available item by item. Agreement with an edition is not necessarily agreement with every legitimate reading. Specialist validation remains open.

## Run the benchmark

Python 3.10+. Install dependencies, then hydrate the images (only required for inference). The scorer can run offline on stored predictions immediately after cloning.

```sh
python3 -m pip install -r harness/requirements.txt
python3 scripts/hydrate.py --track main
python3 scripts/run_openrouter.py --list
# Optional paid inference: use your own environment key, never put a key in the repo.
python3 scripts/run_openrouter.py --model google/gemini-4-hydrogen --budget 47 --dev-only
python3 scripts/update_leaderboard.py
```

By default the runner screens pinned representative model families plus newly listed eligible image-input models. Use repeated `--model` arguments to target specific IDs. The OpenRouter sweep requests a fixed prompt and a max-token setting of 2,048 (providers may account additional reasoning tokens), and two development probes to estimate a model's full-screen cost. Full dev runs precede full test runs in dev-accuracy order. Tests also start with two probes. The cumulative ledger is `spend.csv`; the runner reserves an advertised worst-case charge before each request and stops new calls below USD 47. Ambiguous transport failures consume their full preflight reservation against the hard cap; they are not retried or claimed as metered charges. An HTTP 402 stops new paid requests, with no automatic credit purchases. After funding is available, explicit `--retry-rejected` permits retrying zero-charge HTTP 402/429 attempts and retains old receipts. Use an empty ledger/prediction workspace for a separate budget; on a populated clone, prior recorded charges count toward the cap. The code does not buy credits.

Use the same image-only prompt as the sweep. Predictions are JSON face arrays in physical-line order, e.g.:

```json
{"obverse":["2(disz) udu","ki [...] ta"],"reverse":["x"]}
```

Use x for an unreadable sign, [...] for a lost passage, and an empty array for an unread face. Use an unplaced array when needed. Do not include captions, line numbers or translations. Missing, malformed and refused outputs earn no reading credit. The opaque IDs are in the track prompt file and each prediction filename is `<id>.json`.

```sh
# Score the stored smoke prediction offline:
python3 harness/bench.py score --track main --split dev --ids T17c733785d5c --pred predictions/v0-smoke
# Score a full submission:
python3 harness/bench.py score --track main --split test --pred predictions/my-model/main-test --out results/my-model--main-test.json
```

Other tracks: `converted`, `split`, `witness`, `join`. A separately budgeted Hittite inference run can use `scripts/run_openrouter.py --hittite-model MODEL_ID`; it uses the same 55 frozen fragments and checks two-probe cost before proceeding. Use `--split all` for the complete Hittite/retrieval cohort. Photos and gold are separated; the inference adapter only consumes photos and the fixed prompt. The keys are public solely for reproducible academic scoring under the [component licenses](LICENSES.md). The original items and digests are in `data/prompts`, `data/provenance` and `data/hashes`.

## Submit a model

Open a pull request with one prediction folder and a short run statement: exact model ID and version, release date/source, run date, inference settings, all external-resource or training overlap, image tools, timing and cost (if available). State any failures. Never include API keys. Maintainers rerun the fixed scorer on the full cohort, retain the result JSON and regenerate the table. Incomplete or changed cohorts and runs that used additional information are reported separately. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Related work

Cheng, Lu and Anderson's [TabletVLM](https://arxiv.org/abs/2611.35339) (November 2026) already benchmarks Ur III photo transcription with sign-normalized error metrics. Electronic Babylonian Library's [image detection and matching study](https://arxiv.org/abs/2606.22608) also compares predicted sign sequences with scholarly transliterations. This benchmark instead uses a multi-genre, ordered ATF reading task, an open scorer with costs and damage metrics, and separate retrieval tasks with wrong-tablet controls. This is not a claim to be the first cuneiform OCR benchmark; the metrics are not directly interchangeable.

## Citation and AI disclosure

Craig Vander Galien (2026), *Cuneiform Photo Transliteration Benchmark*, v1.0. ORCID [0009-0002-7714-2210](https://orcid.org/0009-0002-7714-2210). DOI: pending (not yet assigned). Cite the underlying scholarly editions and Yale photograph credits as specified in [LICENSES.md](LICENSES.md).

Codex, Claude and Gemini contributed to benchmark construction, code, automated checks and analysis. Model predictions are machine-generated; the reference readings come from scholarly editions. Responsibility for the release rests with Craig Vander Galien.
