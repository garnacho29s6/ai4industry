# DEV3.3 — Bounded Neural-assisted Planning (diagnostic shadow)

DEV3.2 remains authoritative. New internal `NeuralShadow` accepts candidate
surface IDs from a trusted inference provider only after DEV3.2 abstains.
It never changes a production answer, never accepts an external source binding,
and is not exposed as an HTTP endpoint. This release does not activate a new
live FTReady route or claim that an encoder is resident alongside Qwen.

## Architecture

- 93 reviewed proposition surface forms, hashed IDs, no answer label or truth
  field in worker input. Both positive and negative hypotheses are represented.
- E5 proposes up to 24 surface IDs; BGE reranks only this bounded pool. Existing
  pinned snapshots and isolated ABI preflight; no new model, no Qwen reload.
- Full phrase equivalence after a small set of explicit lexical rewrites, global
  ambiguity check, exact proof identity, source binding, AND/OR/NOT, option
  verification. No similarity threshold authorizes an inference. Unknown
  paraphrases remain unknown; no guessing conditions or polarity.
- Deterministic normalized lookup and lexical Top-1/3/8/24 are required
  comparators. If those match the neural path, do not deploy neural inference
  merely to replicate their output.

## Reproduce

`python tests/dev33/run33.py --prior /path/to/v226-dev30-shadow-20261215-063653.zip --out /tmp/dev33-report`

Optional: add `--gpu --cache /path/to/model_cache`. No Docker or FTReady required.
CPU replay uses a synthetic manifest of the same 1,630 blocks and pinned old
HTTP responses. No fresh independent test or production integration. GPU
worker sees only query IDs/text and hypothesis IDs/text. It uses historical
parameter budget with conservative reader and other encoder reserves. The
93-surface vector index is new and small; the existing global index is untouched.

Development26 and FreeParaphrase12 are source-led, not independent holdout.
FreeParaphrase12 includes determinate questions outside the equivalence rules;
topic hit counts ignore polarity and must never be called answer accuracy.
Adversarial20 and mandatory abstention44 test false acceptance. The historical
362 proof suite is retained. FreshHoldout60 is not used. GPU execution is optional
and not completed by the local CPU report. The experiment is a bounded neural
linking prototype, not a learned general Vietnamese semantic parser.
