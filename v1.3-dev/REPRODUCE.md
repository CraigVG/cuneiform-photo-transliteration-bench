# v1.3-dev reproducibility

This experiment is **dev only**. It uses the exact 45 `main` dev IDs, same reference editions, parser and scorer 1.3. It does not replace any v1.2 files or alter the existing held-out ranking.

## Image inputs

`data/v1.3-dev/face_regions.json` records normalized rectangles selected visually from the first frozen plate (no reference text consulted). Convention: upper main face is obverse, lower main face is reverse; for horizontal plates the left face is obverse and right is reverse. These are photographic layout conventions, not specialist-confirmed labels. The remainder of the plate, duplicate plate photographs, edges and alternate low-resolution snapshots are not sent. No manual sign annotations are used.

`python3 scripts/build_v13_dev.py` downloads the native-pixel IIIF regions as JPEGs to ignored `data/cache/v13-dev/`; the checked-in `data/v1.3-dev/inputs.json` includes exact region URLs, sizes, SHA-256, order, photographer credit and license. It requires returned JPEGs to match the frozen bytes if the manifest already exists. `python3 scripts/build_v13_dev.py --verify` verifies the local bytes without accessing the network. The source images are Yale Peabody Museum CC0 photographs, Wagensonner and colleagues, as credited in the manifest. These are client-sent native pixels; providers can internally resize images. None of the 90 crops exceeded the hard 8,000-pixel dimension, so none required tiling for that hard limit.

## Inference (paid; optional)

The exact prompt is `harness/bench.py:PROMPT` plus an explicit list of supplied face and tile order (in `scripts/run_v13_dev.py:prompt`). Each receipt records the prompt and image manifest hashes, model/route, token allowance, raw response, parsed reading, usage, and cost or reservation. OpenRouter receipts use metered cost; OpenAI direct estimates the upper charge using full uncached input and standard output rates, including reasoning. OpenAI uses `detail: original`, and a 4,096-token total output allowance, versus the prior 2,048. Fable and Maverick use OpenRouter's default image detail; Fable's high-resolution visual cap is 4,784 tokens/image and its long edge limit is 2,576 px (see [Claude vision docs](https://platform.claude.com/docs/en/build-with-claude/vision)), so some native crops are internally resized. Direct OpenAI rates are [$2 input/$10 output per million tokens under 272k](https://developers.openai.com/api/docs/models/gpt-6.2-sol); no priority/Fast tier. The input-token endpoint preflights the request.

```
python3 scripts/run_v13_dev.py fable --cap 7.43 --workers 2
python3 scripts/run_v13_dev.py sol --cap 5 --workers 4
python3 scripts/run_v13_dev.py maverick --cap 7.43 --workers 2
```

Run separate OpenRouter models sequentially, not concurrently. Request reservations are cumulative by route, checkpointed before generation, and leave at least $1 of live OpenRouter credit. Existing receipts are not repeated; `--retry-inflight` may retry only a clearly identified unbilled OpenRouter in-flight-credit rejection, after its Retry-After period. The configured direct Gemini credentials were rejected by the model-list preflight, so no generation was attempted via Gemini. Never place keys in this repository.

## Offline score and leaderboard

```sh
python3 -m unittest discover -s tests
python3 scripts/score_v13_dev.py
python3 scripts/update_v13_dev.py
```

The same-genre null pairs the prediction against all other gold tablets with exactly matching CDLI catalogue genre (5 groups in dev). It excludes identity. For each gold target, average matched and aligned-column counts over the other predictions and aggregate these counts across targets. Subtract this from the ordinary own-tablet micro accuracy. Bootstrap 5,000 stratified samples of target tablets with replacement, holding the pool of wrong readings fixed; each draw computes the own-minus-wrong difference. Also bootstrap paired protocol changes with the same draw on v1.2 and v1.3. These descriptive intervals reflect target-tablet sampling variation, not model stochasticity or variation of the wrong-reading pool. If a stratum has fewer than two completed rows, no same-genre contrast is possible and it is excluded from incomplete-cohort comparisons. The main scorer can also produce this diagnostic for standard protocol inputs using `bench.py score --wrong-tablet`.

v1.2 was run through OpenRouter; native input crops, face order instruction, direct OpenAI route, and raised GPT output ceiling are different interventions. A difference is not evidence of a pure causal resolution effect. Public gold may have been in model training; the reading gap also does not prove independent decipherment.
