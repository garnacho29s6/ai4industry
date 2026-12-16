# DEV2.9.9-K — Knowledge Completion & Logical Reasoning (advisory)

Additive branch from DEV2.9.8. No runtime or ranking changes. All 55 pending Facts reviewed against the supplied historical textbook; 16 additional directed relationships reviewed (one negative predicate is explicit, not inferred from absence). New API `tests/dev299/verified299.py` requires exact record ID, semantic mode, entity, attribute, scope, conditions, unit and source binding; optional retrieval pool must contain the exact ID. Source conditions are explicit caller inputs, NOT inferred from language or ranking. Do not expose this API as a production answer override. Prior 47+111 facts retain prior engines. The 55 new facts are not supported by the DEV2.9.8 natural language compiler by this change alone.

- `reported`: precise printed table/text value; no modern-standard claim, no inference from empty cells or table examples. 10BASE5 spelling normalized to printed dày. Fiber frequency row means frequency at specified attenuation, not bandwidth.
- `example`: exact example only; no universal termination rule.
- `exact`: scoped stated value.
- `bound`: only entail/refute a bound, not exact value or feasibility.
- `domain`: membership in explicitly given printed interval, not the actual value. Address fields and counts distinct; Modbus broadcast 0 included, not a unicast address. FF only has maximum; no domain membership. Integers required for byte/bit/count.
- `edge`: same subject, predicate, object and context; missing relation UNKNOWN. `excludes` remains an explicit true proposition. NOT/AND/OR use three-valued logic, bounded depth/node count, no inverse, transitive closure, or implications; malformed/unbound atom fails whole expression.

Manifest pinned by SHA256; original record, cell, source block and evidence page hashed. Page-level quarantine unchanged; local review only. Original catalogue stays byte-for-byte unchanged and proof sidecar is additive. PDF 192 image additionally rendered from exact supplied source PDF because original evidence archive lacks this page. Same-author review, not independent adjudication. No web/external source, no holdout, no model training.

CPU reproduction from extracted ZIP (existing local packages NumPy etc.):
```
python tests/dev299/run299.py --prior /path/v226-dev296ab-gpu-20261215-045235.zip --out /path/qa
```
This includes source checks, new contracts, prior DEV2.9.8 CPU replay (not GPU inference). No Colab restart, no model loads, no pip installs. For production, need audited natural language compiler, explicit condition extraction and runtime binding for 55 new records; then independent eval. Remaining relationships are listed rather than implicitly approved. Formula bank and table cells unchanged. 
