# Cuneiform Photo Transliteration Benchmark

Read photographs of ancient cuneiform tablets into ordered, physical-line ATF transliterations. This benchmark measures end-to-end reading agreement with scholarly editions and explores whether the readings help identify related texts.

**Release 1.2 (new inference rerun and no-reading control), scorer 1.3** · [Evaluation design](DESIGN.md) · [Data licenses](LICENSES.md) · [Prior art](PRIOR_ART.md) · [Cite](CITATION.cff)

## Leaderboard

<!-- COVERAGE:START -->
> **Provisional v1.2.** 16 models probed; 10/11 selected development cohorts and 3/8 promoted test cohorts complete. 5 models exited after the two-probe eligibility gate. Public gold and possible training contamination prevent a claim of unseen-image generalization. Remaining: incomplete dev: moonshotai/kimi-k3.1-pro; incomplete test: anthropic/claude-opus-5.5, google/gemini-4-carbon, meta-llama/llama-4-maverick, meta-llama/llama-4-scout, openai/gpt-6.2-astra.
<!-- COVERAGE:END -->

Ranked by micro-averaged aligned sign accuracy (higher is better), and only held-out runs strictly above the no-reading control place. Model prediction files, scores and metered charges are retained for reproducibility. Dev and test are never mixed; failed readings score zero. Non-ok counts include malformed and refused model responses and confirmed input-limit failures. The parser distinguishes parsed responses (including empty arrays), refusals, and unparseable outputs; empty readings still score zero. Verified deterministic model/provider input limits count as zero on the frozen item; funding, routing and unresolved transport errors are recorded but exclude a cohort from ranked comparison. See [attempt coverage](results/attempt_coverage.csv). All metrics are defined in [the design](DESIGN.md). This is end-to-end protocol accuracy: failure to produce the requested JSON is penalized, so it is not a pure sign-recognition score. The [spend ledger](spend.csv) retains every attempt.

<!-- LEADERBOARD:START -->

API attempts: 16 development cohorts (10 complete); 8 test cohorts (3 complete). See [coverage](results/attempt_coverage.csv) for failed or unfinished API attempts and [test cost decisions](results/test-decisions.json) for budget exclusions.

No-reading control (dev): **8.19%** on 45 tablets. Uses only genre and a representative development text (leave-one-out for dev, no held-out labels for test). [Scores](results/control--genre-template--main-dev.json).

No-reading control (test): **7.49%** on 178 tablets. Uses only genre and a representative development text (leave-one-out for dev, no held-out labels for test). [Scores](results/control--genre-template--main-test.json).

### Main-track test (178 tablets; placed above control)

| Model | Route | Placement | Release/catalog date¹ | Run date (UTC) | Sign accuracy ↑ | Line SER ↓ | Mean line SER ↓ | Numeral accuracy ↑ | Abst. P/R | Searchable lines ↑ | Ur III ↑ | OB ↑ | Damaged ↑ | USD/tablet | s/tablet | n | Non-ok | Parsed¹¹ | Refused¹¹ | Unparseable¹¹ | Unknown legacy | Rerun |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| No model exceeded the control | — | — | — | — | — | — | — | — | — | — | — | — | — | — | — | — | — | — | — | — | — | — |

### Completed test runs that did not place

| Model | Route | Placement | Release/catalog date¹ | Run date (UTC) | Sign accuracy ↑ | Line SER ↓ | Mean line SER ↓ | Numeral accuracy ↑ | Abst. P/R | Searchable lines ↑ | Ur III ↑ | OB ↑ | Damaged ↑ | USD/tablet | s/tablet | n | Non-ok | Parsed¹¹ | Refused¹¹ | Unparseable¹¹ | Unknown legacy | Rerun |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [anthropic/claude-fable-5.2](results/anthropic--claude-fable-5.2--main-test.json) | OpenRouter | Below/equal control | 2026-11-09 | 2026-12-08 | 4.85% | 103.42% | 100.49% | 6.21% | 6.30% / 39.20% | 0.95% | 8.02% | 6.14% | 0.44% | $0.09555 | 14.6 | 178 | 3 | 98.31% | 0.00% | 1.69% | 0.00% | No |
| [openai/gpt-6.2-sol](results/openai--gpt-6.2-sol--main-test.json) | OpenRouter | Below/equal control | 2026-11-17 | 2026-12-08 | 0.96% | 105.00% | 100.85% | 5.24% | 4.09% / 38.55% | 0.00% | 3.44% | 0.51% | 0.00% | $0.02676 | 38.2 | 178 | 14 | 92.13% | 0.00% | 7.87% | 0.00% | No |
| [qwen/qwen4-max](results/qwen--qwen4-max--main-test.json) | OpenRouter | Below/equal control | 2026-11-16 | 2026-12-08 | 0.14% | 132.47% | 117.45% | 1.79% | 2.28% / 37.63% | 0.00% | 0.46% | 0.06% | 0.00% | $0.01203 | 16.3 | 178 | 9 | 94.94% | 0.00% | 5.06% | 0.00% | No |

### Development screen (45 tablets; not a held-out ranking)

| Model | Route | Placement | Release/catalog date¹ | Run date (UTC) | Sign accuracy ↑ | Line SER ↓ | Mean line SER ↓ | Numeral accuracy ↑ | Abst. P/R | Searchable lines ↑ | Ur III ↑ | OB ↑ | Damaged ↑ | USD/tablet | s/tablet | n | Non-ok | Parsed¹¹ | Refused¹¹ | Unparseable¹¹ | Unknown legacy | Rerun |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [anthropic/claude-fable-5.2](results/anthropic--claude-fable-5.2--main-dev.json) | OpenRouter | Dev screen | 2026-11-09 | 2026-12-08 | 4.71% | 102.21% | 102.34% | 11.56% | 8.96% / 60.24% | 0.29% | 7.00% | 4.80% | 0.27% | $0.08582 | 14.1 | 45 | 1 | 97.78% | 0.00% | 2.22% | 0.00% | No |
| [openai/gpt-6.2-astra](results/openai--gpt-6.2-astra--main-dev.json) | OpenRouter | Dev screen | 2026-11-17 | 2026-12-08 | 3.93% | 99.65% | 96.68% | 22.54% | 6.43% / 57.09% | 0.29% | 7.06% | 3.48% | 0.00% | $0.08913 | 42.2 | 45 | 0 | 100.00% | 0.00% | 0.00% | 0.00% | No |
| [openai/gpt-6.2-sol](results/openai--gpt-6.2-sol--main-dev.json) | OpenRouter | Dev screen | 2026-11-17 | 2026-12-08 | 2.15% | 102.98% | 99.84% | 20.23% | 5.27% / 57.09% | 0.14% | 4.82% | 1.37% | 0.13% | $0.02386 | 25.7 | 45 | 2 | 95.56% | 0.00% | 4.44% | 0.00% | No |
| [meta-llama/llama-4-maverick](results/meta-llama--llama-4-maverick--main-dev.json) | OpenRouter | Dev screen | 2025-04-05 | 2026-12-08 | 0.89% | 142.02% | 111.03% | 5.78% | 2.38% / 12.20% | 0.43% | 2.08% | 0.45% | 0.63% | $0.00191 | 8.2 | 45 | 5 | 88.89% | 0.00% | 11.11% | 0.00% | No |
| [anthropic/claude-opus-5.5](results/anthropic--claude-opus-5.5--main-dev.json) | OpenRouter | Dev screen | 2026-09-22 | 2026-12-08 | 0.46% | 120.41% | 108.61% | 0.58% | 4.66% / 74.41% | 0.00% | 0.56% | 0.57% | 0.00% | $0.03713 | 9.2 | 45 | 0 | 100.00% | 0.00% | 0.00% | 0.00% | No |
| [google/gemini-4-carbon](results/google--gemini-4-carbon--main-dev.json) | OpenRouter | Dev screen | 2026-11-10 | 2026-12-08 | 0.44% | 99.81% | 99.80% | 4.62% | 36.73% / 7.09% | 0.00% | 1.02% | 0.00% | 0.98% | $0.04738 | 44.5 | 45 | 43 | 4.44% | 0.00% | 95.56% | 0.00% | No |
| [meta-llama/llama-4-scout](results/meta-llama--llama-4-scout--main-dev.json) | OpenRouter | Dev screen | 2025-04-05 | 2026-12-08 | 0.23% | 112.09% | 105.76% | 0.58% | 6.37% / 33.07% | 0.00% | 0.27% | 0.26% | 0.00% | $0.00053 | 11.3 | 45 | 6 | 86.67% | 0.00% | 13.33% | 0.00% | No |
| [qwen/qwen4-max](results/qwen--qwen4-max--main-dev.json) | OpenRouter | Dev screen | 2026-11-16 | 2026-12-08 | 0.07% | 134.08% | 121.94% | 1.73% | 3.15% / 55.91% | 0.00% | 0.22% | 0.00% | 0.00% | $0.01061 | 15.8 | 45 | 3 | 93.33% | 0.00% | 6.67% | 0.00% | No |
| [anthropic/claude-sonnet-5.5](results/anthropic--claude-sonnet-5.5--main-dev.json) | OpenRouter | Dev screen | 2026-09-28 | 2026-12-08 | 0.06% | 107.62% | 103.57% | 0.58% | 3.73% / 39.37% | 0.00% | 0.23% | 0.00% | 0.00% | $0.01707 | 5.6 | 45 | 0 | 100.00% | 0.00% | 0.00% | 0.00% | No |
| [x-ai/grok-4.7](results/x-ai--grok-4.7--main-dev.json) | OpenRouter | Dev screen | 2026-09-21 | 2026-12-08 | 0.00% | 107.66% | 107.11% | 0.00% | 3.18% / 10.63% | 0.00% | 0.00% | 0.00% | 0.00% | $0.05336 | 102.3 | 45 | 3 | 93.33% | 0.00% | 6.67% | 0.00% | No |

### Parse audit — every attempted cohort

| Model | Track / split | Responses / expected | Parsed¹¹ | Empty parsed | Refused¹¹ | Unparseable¹¹ | Unknown legacy | Raw retained | Unicode signs flagged | Rerun |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| anthropic/claude-fable-5.2 | main / dev | 45/45 | 97.78% | 0 | 0.00% | 2.22% | 0.00% | 45 | 0 | No |
| anthropic/claude-fable-5.2 | main / test | 178/178 | 98.31% | 0 | 0.00% | 1.69% | 0.00% | 178 | 0 | No |
| anthropic/claude-opus-5.5 | main / dev | 45/45 | 100.00% | 0 | 0.00% | 0.00% | 0.00% | 45 | 0 | No |
| anthropic/claude-opus-5.5 | main / test | 2/178 | 100.00% | 0 | 0.00% | 0.00% | 0.00% | 2 | 0 | Yes |
| anthropic/claude-sonnet-5.5 | main / dev | 45/45 | 100.00% | 1 | 0.00% | 0.00% | 0.00% | 45 | 0 | No |
| google/gemini-3.8-flash | main / dev | 2/45 | 0.00% | 0 | 0.00% | 100.00% | 0.00% | 2 | 0 | Yes |
| google/gemini-4-carbon | main / dev | 45/45 | 4.44% | 0 | 0.00% | 95.56% | 0.00% | 45 | 0 | No |
| google/gemini-4-carbon | main / test | 2/178 | 0.00% | 0 | 0.00% | 100.00% | 0.00% | 2 | 0 | Yes |
| google/gemini-4-hydrogen | main / dev | 2/45 | 0.00% | 0 | 0.00% | 100.00% | 0.00% | 2 | 0 | Yes |
| google/gemini-4-neon | main / dev | 2/45 | 0.00% | 0 | 0.00% | 100.00% | 0.00% | 2 | 0 | Yes |
| meta-llama/llama-4-maverick | main / dev | 45/45 | 88.89% | 0 | 0.00% | 11.11% | 0.00% | 45 | 0 | No |
| meta-llama/llama-4-maverick | main / test | 151/178 | 82.12% | 0 | 0.00% | 17.88% | 0.00% | 151 | 0 | Yes |
| meta-llama/llama-4-scout | main / dev | 45/45 | 86.67% | 0 | 0.00% | 13.33% | 0.00% | 45 | 0 | No |
| meta-llama/llama-4-scout | main / test | 177/178 | 90.96% | 0 | 0.00% | 9.04% | 0.00% | 177 | 0 | Yes |
| moonshotai/kimi-k3.1-pro | main / dev | 35/45 | 94.29% | 1 | 0.00% | 5.71% | 0.00% | 35 | 0 | Yes |
| openai/gpt-6.1-terra | main / dev | 2/45 | 100.00% | 2 | 0.00% | 0.00% | 0.00% | 2 | 0 | Yes |
| openai/gpt-6.2-astra | main / dev | 45/45 | 100.00% | 2 | 0.00% | 0.00% | 0.00% | 45 | 0 | No |
| openai/gpt-6.2-astra | main / test | 2/178 | 100.00% | 0 | 0.00% | 0.00% | 0.00% | 2 | 0 | Yes |
| openai/gpt-6.2-sol | main / dev | 45/45 | 95.56% | 0 | 0.00% | 4.44% | 0.00% | 45 | 0 | No |
| openai/gpt-6.2-sol | main / test | 178/178 | 92.13% | 10 | 0.00% | 7.87% | 0.00% | 178 | 0 | No |
| qwen/qwen4-max | main / dev | 45/45 | 93.33% | 2 | 0.00% | 6.67% | 0.00% | 45 | 0 | No |
| qwen/qwen4-max | main / test | 178/178 | 94.94% | 12 | 0.00% | 5.06% | 0.00% | 178 | 0 | No |
| x-ai/grok-4.7 | main / dev | 45/45 | 93.33% | 5 | 0.00% | 6.67% | 0.00% | 45 | 0 | No |
| z-ai/glm-5.4 | main / dev | 2/45 | 0.00% | 0 | 0.00% | 100.00% | 0.00% | 2 | 0 | Yes |

¹¹ Parse, refusal and unparseable rates use returned model responses as the denominator; verified deterministic input limitations are scored zero but excluded from that denominator. Explicit empty arrays are parsed but earn zero reading credit. Every v1.2 paid attempt retains an independently saved raw response (null only when no HTTP response arrived). Historical v1.0 and v1.1 results remain accessible in Git history, but are not mixed into these scores.

<!-- LEADERBOARD:END -->

¹ OpenRouter's catalog creation date is the consistently available dated model identifier; it is a release/listing-date proxy, not a claim of the exact first vendor release. For independent submissions, use the documented provider release date. The route column records how inference was served; the model identifier names its family. See the [catalog snapshot](results/model-catalog.json). The archived initial sweep retained verbatim text for only a subset of responses. Since v1.1 every dispatched OpenRouter attempt has an independent raw response checkpoint under `attempts/` (null if no HTTP response arrived), with API key redaction; predictions retain the separate parse status and Unicode-sign flag.

Historical separate-cohort context: Claude Fable 5.2 achieved 14.0% on five pilot tablets and 8.6% on a 55-tablet held-out sample. Neither cohort qualifies for this leaderboard.

### Audit of v1.2 (2026-12-08)

The low scores are real: the photographs show the right tablets and the scorer gives the gold 100%. The audit fixed one scorer bug and leaves the issues below open.

- **Scorer 1.3 fix.** The scorer now reads accented vowels as homophone indices (ú = u2, ù = u3), superscript determinatives as braces (ᵈutu = {d}utu), and strips ⌈⌉ and ˹˺ half brackets as well as ⸢⸣. Before the fix, a perfect reading written with accents scored 92%. Stored predictions rarely use these forms, so the only published change is Claude Fable 5.2 on test, from 4.84% to 4.85%. All stored predictions were rescored offline with `scripts/rescore_offline.py`.
- **How much of a score comes from the photograph.** Each model's readings were also scored against a different tablet of the same genre, across all 79 cyclic shifts. Claude Fable 5.2 scores 3.20% on the wrong tablet and 4.85% on the right one, so about 1.6 points of its score (95% interval 0.9 to 2.4) depend on the photograph and the rest comes from formulaic text. GPT-6.2 Sol gains 0.4 points and Qwen4-Max gains nothing. GPT-6.2 Sol and Qwen4-Max write x for 94% and 97% of their signs.
- **Scorer limits kept by design.** Lines are aligned one-to-one within a face, so a correct reading that breaks lines differently loses about half its credit: merging line pairs scores 45% and splitting each line scores 54%. A reading assigned to the wrong face scores near zero (6.7% with the faces swapped). Numeral units and sign-value choices count as the edition gives them. The BDTNS edition of 12 SAT 2 test tablets scores 67% against the CDLI gold (split at the CDLI face boundary, seal lines removed).
- **Data issues in a 25-tablet photo sample.** All 25 photographs show the catalogued tablet. YBC 4530 (YOS 2, 91) has lost its inscribed surface since publication, so its 14 gold lines cannot be read from the photograph. The CDLI edition of SAT 2, 0550 puts its reverse lines under the obverse. MLC 315 (YOS 13, 116) probably has the edition's obverse on the lower face of the plate. In addition, 36 test tablets supply the same plate twice. The gold is unchanged until a specialist reviews these items.

<!-- V13_DEV:START -->
### v1.3-dev: native-resolution face crops (experimental)

**Development only — not a held-out ranking.** Same 45 tablets and scorer 1.3, with native-pixel obverse and reverse crops from the licensed source plate, no repeated plate, and explicitly ordered faces. No test images, predictions, labels, or scores changed.

The **reading gap** is signed percentage points of own-tablet aligned sign accuracy minus wrong-tablet accuracy. For each gold tablet we score every other reading of the same catalogue genre, average matched/column counts, and micro-average across target tablets. CIs use 5,000 stratified paired bootstrap draws over target tablets, conditional on the fixed wrong-reading pool. Unlike the v1.2 audit's tier shuffles, this uses exact catalogue genre. Partial cohorts are shown only on their paired subset and are not ranked.

| Model (v1.3 route) | Paired n | v1.2 own | v1.2 wrong | v1.2 gap (95% CI) | v1.3 own | v1.3 wrong | v1.3 gap (95% CI) | Δ own (95% CI) | Δ gap (95% CI) | USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| anthropic/claude-fable-5.2 (OpenRouter) | 45/45 | 4.71% | 3.57% | +1.15 [-0.41, +2.85] | 5.90% | 4.29% | +1.61 [-0.12, +3.57] | +1.18 [-0.95, +3.43] | +0.46 [-1.81, +2.80] | $5.300 |
| gpt-6.2-sol (OpenAI) | 45/45 | 2.15% | 1.08% | +1.07 [+0.22, +2.02] | 2.09% | 0.99% | +1.11 [+0.30, +2.04] | -0.05 [-0.77, +0.66] | +0.04 [-0.70, +0.78] | $2.167 |
| meta-llama/llama-4-maverick (OpenRouter) | 45/45 | 0.89% | 0.96% | -0.07 [-0.41, +0.32] | 0.35% | 0.39% | -0.04 [-0.30, +0.30] | -0.55 [-0.90, -0.23] | +0.03 [-0.38, +0.41] | $0.127 |
| gemini-4-carbon (Gemini) | 0/45 | 0.44% | 0.33% | +0.11 [-0.59, +0.87] | — | — | — | — | — | $0.00 |

No completed model shows a clearly positive reading-gap change in this development comparison.

Parse coverage (v1.2 → v1.3): anthropic/claude-fable-5.2: 44/45 → 42/45 parsed; 3 v1.3 length stops; gpt-6.2-sol: 43/45 → 45/45 parsed; 0 v1.3 length stops; meta-llama/llama-4-maverick: 40/45 → 23/45 parsed; 22 v1.3 length stops.

Existing v1.2 no-reading genre-template control: own **8.19%**, wrong **17.54%** (not a comparable reading gap: a wrong target can be the exact gold template copied into another tablet's prediction).

The direct Gemini API denied access (403 for the configured Gemini key; 400 for the alternate Google key), so no v1.3 Gemini score is reported. GPT-6.2 Sol used direct OpenAI, original image detail and 4,096 total output tokens instead of OpenRouter's 2,048-token limit; this is a protocol comparison, not an isolated resolution effect. Claude's provider may internally downscale native-pixel crops to its vision limits. OpenRouter charges are returned billing receipts; OpenAI charges are conservative standard-price estimates from returned usage.

[Exact image manifest](data/v1.3-dev/inputs.json) · [Score receipts and intervals](v1.3-dev/scores.json) · [CSV](v1.3-dev/leaderboard.csv) · [Reproduce](v1.3-dev/REPRODUCE.md)
<!-- V13_DEV:END -->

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
python3 -m unittest discover -s tests -v
python3 scripts/hydrate.py --track main
python3 scripts/run_openrouter.py --list
# For a new funded run, prepare an isolated workspace with a new spend ledger.
# Use your own environment key; never put a key in the repo.
# python3 scripts/run_openrouter.py --model google/gemini-4-hydrogen --budget 48 --dev-only
python3 scripts/update_leaderboard.py
```

The OpenRouter runner uses a fixed prompt, the frozen photo bytes, and a requested generation limit of 2,048 tokens (some providers additionally account reasoning tokens). In v1.2 we first probed the named frontier models and earlier leaders on the two fixed development tablets, then screened those with at least one nonempty parsed reading ([execution plan](results/execution-plan.json)). Only complete 45-tablet screens may qualify for promotion; the highest eight by sign accuracy, ties by model ID, are eligible for the 178-tablet test. Test cohorts also receive two cost probes. Test cohorts are attempted in development rank order; the larger reservations within a cohort are dispatched first to avoid stranding large-image tablets late in the budget. Incomplete cohorts are not ranked.

The [no-reading control](scripts/no_reading_control.py) predicts a representative development text of the given genre, selected by within-genre agreement. It uses leave-one-out selection for development and only development texts for held-out test. The control uses genre metadata but neither photographs nor held-out labels; it measures generic textual overlap, not an image reader. To place on the test leaderboard, a complete model run must strictly exceed that score. Completed sub-threshold runs are shown separately.

The cumulative metered ledger is `spend.csv`, with route recorded for each attempt. This rerun has a $48 hard cumulative OpenRouter cap, live credit checks before dispatch and a $2 credit floor. Reservations use the advertised context and completion bounds, or a narrower conservative bound based on [OpenAI image token limits](https://developers.openai.com/api/docs/guides/images-vision), [Claude image token limits](https://platform.claude.com/docs/en/build-with-claude/vision), and explicit generation ceilings obeyed in prior receipts. The ledger retains the actual reservation for every attempted request. An ambiguous transport failure retains its entire reservation. No credit purchases or automatic retries of ambiguous billed generations occur. An HTTP 402 halts dispatch. Explicit `--retry-rejected` is available for zero-charge 402/429 attempts only. New versions must use a fresh isolated ledger and prediction workspace to avoid mixing parser versions; historical artifacts remain in the v1.1 Git history.

Use the same image-only prompt as the sweep. Predictions are JSON face arrays in physical-line order, e.g.:

```json
{"obverse":["2(disz) udu","ki [...] ta"],"reverse":["x"]}
```

Use x for an unreadable sign, [...] for a lost passage, and an empty array for an unread face. Use an unplaced array when needed. Do not include captions, line numbers or translations. Missing, unparseable and refused outputs earn no reading credit. Parser 1.1 accepts fenced JSON, JSON surrounded by prose, standard face aliases, nested line/column lists, and explicitly numbered physical lines. It normalizes ATF spelling conventions and preserves determinatives and damage markers. Unicode cuneiform glyphs are retained and flagged, not guessed into ambiguous phonetic values; they cannot earn ATF matches. Edges are excluded per the original prompt. The opaque IDs are in the track prompt file and each prediction filename is `<id>.json`.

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

Craig Vander Galien (2026), *Cuneiform Photo Transliteration Benchmark*, v1.2. ORCID [0009-0002-7714-2210](https://orcid.org/0009-0002-7714-2210). DOI: pending (not yet assigned). Cite the underlying scholarly editions and Yale photograph credits as specified in [LICENSES.md](LICENSES.md).

Codex, Claude and Gemini contributed to benchmark construction, code, automated checks and analysis. Model predictions are machine-generated; the reference readings come from scholarly editions. Responsibility for the release rests with Craig Vander Galien.
