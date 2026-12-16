# DEV2.9.7 — Knowledge Verification & Ontology Expansion (CPU branch)

Additive experiment on DEV2.9.6AB. All 374 pre-existing ZIP members remain byte-identical. No changes to Qwen, existing production hooks, global retrieval catalogue, encoder checkpoints, legacy source gates or FreshHoldout60.

## Scope and results

- Original source PDF SHA-256: `2444f815d5a2eb1c6835d25d1c4a2a804261f146bb38c9b7ff45f3d7a3dae627`.
- 111 additional distinct Facts, 121 scoped fact entries and 3 explicit relationship entries, all separately checked against pinned scan pages. 47 legacy-ready facts + 111 new facts = 158/213 distinct records with some offline structured proof path (not production or natural-language coverage). 55 facts remain pending, including 52 page-quarantined records.
- 53 new Facts from MBP tables 2.5–2.7 use a narrowly bound *reported table cell* path; 54 scoped entries because the station-count cell has two attributes. Existing page-level quarantine remains enforced everywhere else. These are not independent physical limits, equations, or guarantees about modern standards.
- For other entries: typed AWG, PROFIBUS, FF, RS-232/422/485, explicit contextual bounds for DeviceNet/INTERBUS/AS-i/Modbus/FF, and 3 direct relations. Printed bipolar values are not intervals; bit-time/character-time are different types. The table 2.6 printed power is not recomputed U×I.
- 2,414 records structurally audited; relationship conflicts, blank/derived cells, formula-reference and domain checks and caller-assertion constraints documented, not wholesale independently verified.
- All authorizations false. No model calls, GPU or FTReady required. Same-author source-derived tests; no held-out evaluation.

## Files

- `tests/dev297/review_manifest.json`: reviewed identity-pinned evidence, full exact contexts and new typed attributes.
- `tests/dev297/build_review.py`: explicit visual review transcription and manifest builder, not an auto-promotion tool. Must be supplied matching source PDF; manifest is pinned in verifier.
- `tests/dev297/verified297.py`: structured proof API; returns PASS/FAIL/UNKNOWN with provenance. Only explicit context, never learned selection. `reported` denotes the printed value, `bound` denotes universal bounds (not proof of attainability), `edge` denotes exact explicit relationship only. Query format is entity, attribute, scope, context, dimension, mode, op, value, unit. Numeric value is a decimal string in an explicit accepted unit.
- `tests/dev297/audit297.py`: structural audit and sidecar to original global index IDs. Navigation alone never authorizes a proof. Original catalogue hash unchanged.
- `tests/dev297/test_dev297.py`: source sweep, adversarial scope/source/unit tests and option permutations.
- `tests/dev297/run297.py`: source verification, new/old contract tests, reports, prior CPU evaluation.

## Reproduce

From extracted source, with the usual CPU dependencies (numpy, networkx, sympy, pydantic etc.) already installed:

```bash
export PYTHONPATH=overlay:tests/dev29:tests/dev294:tests/dev295:tests/dev296:tests/dev297:tools
python tools/verify_source.py
python tests/dev297/run297.py --out /tmp/dev297-qa
```

No install is performed by this runner. `verify_source.py` materializes and verifies the nested reviewed evidence archives. Optional GPU mocking tests may skip if torch is absent. Do not substitute arbitrary data if the exact source is missing.

## Example (structured claim, not natural-language parser)

```python
from verified297 import VerifiedKnowledge
from fullbook.bridge import blocks
v = VerifiedKnowledge()
# This binding is a source-only fixture. In a real system, use actual verified runtime binding.
b = {'matched_blocks': frozenset(blocks()), 'matched_assets': frozenset()}
c = {'entity':'IEC 1158-2', 'attribute':'cable length limit', 'scope':'table 2.7',
     'context':{'supply_type':'IV','total_current_ma':'250','area_mm2':'0.8'},
     'dimension':'distance_m','mode':'reported','op':'eq','value':'1300','unit':'m'}
print(v.evaluate(c,b))  # PASS; automatic_answer_allowed=False
```

The following must be UNKNOWN: same claim without current or area, unsupported current, wrong dimension/mode, missing bound source. The query is NOT automatically compiled from natural language, and does not go into production. Future integration must independently establish the structured context from the question and prove the runtime source binding.
