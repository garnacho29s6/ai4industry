# DEV2.9.8 — Verified Hybrid Retrieval

Additive source-only experiment on DEV2.9.7, with the exact GPU report DEV2.9.6AB. All production files and existing review manifests are unchanged. No automatic answer authorizations.

## Architecture
- `tests/dev298/hybrid298.py`: verifies the immutable 4,044-card catalogue; BM25 + E5 RRF and same-source expansion; optional adaptive BGE on original <=24 pool only when lexical/dense top-1 disagree. Preserve the graph rank anchor and fuse remaining ranks. A separate union of graph, pre-expansion RRF, E5 top-24 and BM25 top-10 protects candidates (max 82). A wider pool is not Hit@24. No score establishes truth.
- `compiler298.py`: explicit bounded Vietnamese table/bound grammar; attribute, entity, scope, conditions from stem; no use of options to resolve those fields. Literal values require explicit verbatim request; bipolar notation and strict bounds preserved; equivalent numeric duplicate choices rejected.
- `ProofBridge`: exact reviewed identity + optional navigation membership + independently supplied caller source binding; all options must have a verified state and valid cardinality. No retrieval-created bindings, no inference from missing relations, no page-wide quarantine bypass.
- `planner298.py`: deterministic direct proof and existing generalized planner; optional retrieval-restricted proof route. Advisory only.
- `replay298.py`: authentic historical GPU rank replay and CPU tests. 121 source-led natural-language fixtures for 111 reviewed fact IDs; three reviewed relationship entries remain structured-only. 55 unreviewed facts remain quarantined/pending; no new knowledge promotion.
- `neural298.py`, `score298.py`, `run298.py`: optional fresh GPU evaluation on these 121 stems, no answers/options/gold to models, exact prior E5 vector array reused (no re-embedding catalogue); sequential pinned checkpoints and successful ABI preflight from DEV2.9.6. BGE cannot create candidates and only changes ordering, not proof membership in this experiment.

## Run
```
python tests/dev298/run298.py --prior /path/v226-dev296ab-gpu-20261215-045235.zip --out /path/report
```
Optional fresh GPU: add `--gpu --base /path/v226-dev282-linking-20261214-161316.zip --cache /path/model_cache`. Use supplied notebook. No Docker, Qwen, FTReady, venv, or fresh embedding index. GPU path not yet executed on real GPU in DEV2.9.8. CPU contracts + prepare/scoring interface checked locally. Historical replay uses recorded scores, not new model inference. The tests use explicit source fixture bindings, not the runtime document matcher or independent holdout. No FreshHoldout60 usage. No production regression claims beyond the tests actually run.
