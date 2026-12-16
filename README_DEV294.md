# DEV2.9.4 — Typed Semantic Verification & Encoder Cascade Replay

Offline experiment only, additive to DEV2.9. All original archive members unchanged. No change to production, Qwen, Vi-MRC, runtime, or benchmark. FreshHoldout60 not accessed. No new GPU inference.

## What is implemented

- `tests/dev294/ontology.py`: bounded, full-consumption compositional grammar over six typed attribute IDs (input/output impedance, common-mode voltage, identifier width, entire cable length, network segment length). Directional aliases assume the documented interface-property context: transmitter/receiver endpoint impedance refers to output/input impedance respectively. Other contexts, unknown modifiers, compounds and ambiguity are not resolved by similarity. Not a general semantic ontology.
- `planner.py`: retains old exact route, parser, candidate generation, scope/condition and quantity checks, bound evidence routing, three-state proof and option verification. New verified route requires a single compatible typed signature and scoped plan. No numerical facts, exam answers or gold passed to policy. Unsupported or unresolved input abstains. Advisory only, not runtime binding.
- `policies.py`: exact replay of original lexical/BGE/E5 thresholds; acceptance agreement; E5 top-2 / top-3 candidate shortlist followed by BGE reranking using saved scores; guarded top-3 requires symbolic attribute equivalence. Replayed BGE scores were computed on the full original batch. A real shortlist batch may differ slightly numerically. Pair counts are theoretical, not measured speed or actual corpus retrieval. A shortlist can hide hard negatives.
- `replay.py`: verifies pinned original report ZIP SHA, source and case identity, completeness, candidate set equality and stored baseline decisions. Re-executes symbolic reasoning. All 58 cases are source-led known development probes. Results are post-hoc, not independent calibration. No parameter thresholds changed.
- `test_dev294.py`: new positive and negative metamorphic fixtures anchored to six known source templates, not independent holdout. Full parser+proof, permutation, polarity, missing source, budget, unknown context and misleading attribute checks.

## Observed local replay (58 known probes)

| Mode | Correct hard candidates /19 | Required abstain /20 | Old CPU /19 | Wrong candidates |
|---|---:|---:|---:|---:|
| Lexical | 2 | 20 | 19 | 0 |
| BGE | 8 | 18 | 19 | 2 |
| E5 | 7 | 18 | 19 | 2 |
| Agreement | 6 | 19 | 19 | 1 |
| Cascade top-2 | 8 | 18 | 19 | 2 |
| Cascade top-3 | 8 | 18 | 19 | 2 |
| Guarded cascade top-3 | 8 | 20 | 19 | 0 |
| Typed verified CPU | 19 | 20 | 19 | 0 |

Top-2 retains 18/19 gold attributes, top-3 retains 19/19; theoretical BGE pairs across 26 ranked groups fall from 220 to 52/75. Both raw cascades retain false accepts. Agreement still accepts a wrong part/whole interpretation. The typed grammar was developed after reading these failures, so its apparent coverage gain is exploratory. Do not claim generalization, measured cascade latency, production accuracy or a completed neural planner. Keep unknown terms out of direct symbolic decisions; neural retrieval/ranking remains optional advisory evidence.

## Run (CPU only)

Unzip source; from project root execute:

```sh
python tools/verify_source.py
PYTHONPATH=overlay:tests/dev29:tests/dev294 python tests/dev294/test_dev294.py
PYTHONPATH=overlay:tests/dev29:tests/dev294 python tests/dev294/replay.py --prior /path/to/v226-dev293-standalone-20261214-171733.zip --out /path/to/report
```

The pinned previous GPU report is required, not the actual model checkpoints. No need to restart Colab or load Qwen/encoders. Existing Python environment must support old symbolic source (e.g. Pydantic 2, NetworkX, SymPy). No dependency changes made by notebook. Historical 54/54 was not rerun; no production promotion. Next: independently authored, locked paraphrase/ambiguity test and broader source scope before considering live cascade or runtime activation.
