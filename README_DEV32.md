# DEV3.2 — Bounded Generalized Proposition Reasoning (shadow only)

Extends DEV3.1 without changing baseline production files or catalogue. Opt-in
`AI4I_DEV32_PROP=on` together with `AI4I_DEV31_R2P=on` under `dev30_service`.
Existing proofs have precedence. No automatic answers, no neural model calls,
no changes to Qwen, no FreshHoldout60 access.

## What is new

- `propositions32.json`: 28 additional existing text relationship IDs, 39
  scoped atomic propositions and 93 complete surface forms. A single relation
  may have multiple distinct atoms; e.g. detecting one vs three flipped bits.
  Explicit negatives are justified separately; missing edge is UNKNOWN.
- Pinned record and block hashes plus exact witnesses. The underlying text
  relationships were previously reviewed against the Knowledge Bank transcription;
  this release is not an independent PDF re-audit. Quarantined pages, visual
  edges and conflicts are not newly promoted. The existing reviewed exceptions
  in DEV2.9.9/3.1 remain unchanged.
- Recursive bounded parser of fully explicit Vietnamese propositions; AND
  (`đồng thời`, `; và`), OR (`hoặc`), NOT (`không đúng rằng`) and qualitative
  contrast (`còn`) treated as conjunction of two explicit statements. Mixed
  operators require grouping. No numeric cross-entity comparison solver added.
- Scoped parity option grammar, explicit stem supplies subject. Other generic
  SC/MA/TF require full self-contained proposition in each option; all options
  must be understood. No inference by option elimination from missing evidence.
- Structured lookup for exact semantic parse; optional retrieved pool only
  restricts availability and expands exact shared provenance. Strict evaluation
  of every branch prevents missing evidence hidden by a short circuit. Source
  identity, scope, duplicate options, depth, budget and policy guards.

## Reproduce

Run `python tools/verify_source.py` to unpack existing evidence bundles.
Then `python tests/dev32/test_dev32.py` and
`python tests/dev32/replay32.py --prior /path/to/v226-dev30-shadow-20261215-063653.zip --out /tmp/dev32-report`.
Prior Qwen and E5/BGE results are pinned and reused; local binder uses a synthetic
manifest of the same 1,630 source blocks. No fresh GPU inference. Optional
`tools/run_dev32_gpu.py` follows the same one-server runtime QA protocol and
activates both opt-in flags; sequential neural replay stays optional and
navigation-only. No GPU run is required to reproduce the CPU results.

## Limits and next gate

Exact bounded language, not a learned general Vietnamese parser. Newly supported
parity stem was developed after examining the known regression, so replay is not
an unbiased generalization estimate. No promotion on the basis of passing
source-led tests. Next focus is constrained neural semantic linking to an
independently verified IR, evaluated on a separate development challenge.
