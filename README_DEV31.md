# DEV3.1 — Bounded Retrieval-to-Plan (shadow only)

Extends DEV3.0 and merges DEV3.0.1 QA scorer correction. Default production service and production overlay manifest are unchanged. Opt-in via `AI4I_DEV31_R2P=on` under `dev30_service` only. Runtime output is advisory; existing proof has precedence, original response is returned unchanged. No GPU model, model fine-tuning, or holdout usage added.

## Algorithm

1. Existing unified planner attempts a proof first.
2. If it abstains and budget remains, a full-consumption Vietnamese compiler tries bounded semantic atoms or explicit schema-based table questions. The 11 relation atoms reuse existing reviewed transcription records, with exact source witness and record/block integrity checks. CRC page 205 remains quarantined for general use; CRC order uses the previously pinned DEV2.9.9-K reviewed manifest only. These are source-led grammars developed after inspecting known failures; they are not a learned general NLU system.
3. Stem BM25 plus per-option BM25 candidate pools (no labels/gold) preserve independent evidence. A supplied external retrieval pool is allowed only in internal replay; the service never accepts it from clients. Exact source-block links may expose a candidate reviewed ID, but never provide missing entity, property, scope or conditions. Each option must be understood and bound; absence is UNKNOWN. Scope and table lookup rely on existing reviewed schema, no inferred conditions from retrieved values.
4. Verify each semantic atom or pass schema-bound table claim to the existing typed solver. Reject unsupported, duplicate, nonunique, contradictory/unbound, visual or over-budget cases. Return only shadow diagnostics. No automatic authorization.

## Reproduction

`python tools/verify_source.py` first materializes the evidence PNG bundles. Then:

```
python tests/dev31/test_dev31.py
PYTHONPATH=tests/dev30:tools:overlay python tests/dev30/test_score30.py
python tests/dev31/replay31.py --prior /path/to/v226-dev30-shadow-20261215-063653.zip --out /tmp/dev31-report
```

The replay pins the original report SHA256 and case digest, checks raw question hashes, catalogue and metadata hashes, and uses the recorded Qwen responses and neural pools. It uses a synthetic manifest with the same text blocks, not a live FTReady runtime. No fresh neural inference. The optional GPU notebook activates the new CPU shadow path in one server and re-runs the 362 proof-only and 78 HTTP requests; the QA scorer is corrected. By default optional sequential neural replay is disabled, since previous ranks are available and still describe the same catalogue. If enabled, the existing sequential neural stage remains navigation-only; the new CPU replay is the retrieval-to-plan evaluator for recorded pools.

## Limits

Coverage is measured on known historical cases and source-led paraphrase fixtures, not a held-out question distribution. The branch is restricted to 11 semantic atoms and explicit table schemas. E5/BGE cannot create a plan for arbitrary unseen phrasing, and are not live decision-makers. No production promotion, no FreshHoldout60. No new relationship facts or changes to the original 213 Facts, 140 Relationships, or 4,044 catalogue items. GPU and end-to-end fast path performance must be measured separately before production activation.
