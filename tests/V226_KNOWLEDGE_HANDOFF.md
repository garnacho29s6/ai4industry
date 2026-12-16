# AI4Industry Knowledge Engine v3.1 — Core v226 contract

**Scope:** additive package; no runtime integration, model change, fine-tuning, benchmark or holdout read. All existing v3.0 files are retained byte-identical except the release manifest. All 82 Reviewed v2.0 Formula IDs are preserved. This is a contract/data release, not Core v226 or production authorization.

## Files for Core

| File (under `v226/`) | Purpose |
|---|---|
| `formulas.json` | 82 records, 61 safe numeric ASTs (35 algebraic, 26 discrete expressions), 21 fixed algorithm/lookup dispatch records, 30 explicitly tested inverse transforms |
| `retrieval.json` | Vietnamese/English positive and contrastive negative intent aliases; required slots, confusable IDs and disambiguation conditions |
| `units.json`, `quantity_kinds.json` | 55 case-sensitive units, exact rational scales, semantic kind separate from physical dimensions; textbook 1024 convention for amount only |
| `constraints.json` | 319 predicates: 138 scoped qualitative assertions, 52 typed technical comparisons, 129 numerical domain predicates; legacy global guards retained at root |
| `graph_operations.json`, `graph_adapters.json`, `graph_plans.json` | 82 operation descriptors, 5 explicit adapter contracts, 8 typed graph templates, 12 typed edges; Core executes; MBP/deadline custom nodes remain pending |
| `facts.json`, `fact_index.json` | Unified 213 evidence records with exact-field indexes; protocol association by page overlap is navigation only |
| `table_cells.json`, `table_index.json` | 1,660 coordinate-addressed cells with review status and exact index; blanks remain blank |
| `relationships.json`, `diagram_assets.json` | 140 edges (136 prior plus 4 source conflicts), 187 assets; 79 original diagram relations across 23 assets; figure-region metadata for Fig. 3.11, no invented edge boxes |
| `activation_policy.json` | 10 formula review-gated IDs, 83 flagged table cells, all records remain evidence-only/shadow until Core release authorization |
| `compiler_policy.json` | SymPy/Pint/Z3/NetworkX/Pydantic/RapidFuzz/Hypothesis integration semantics and budget guidance |
| `id_map.json`, `schemas/` | Stable formula mapping, JSON Schema Draft 2020-12, version 3.1.0 |
| `independent/raw_inputs.jsonl` | 2,100 new synthetic single-choice questions, only id+raw |
| `independent/evaluator_gold.jsonl` | Separate typed gold, exact results, graph/inverse targets, expected abstention and label. Evaluator only. |
| `independent/report.json`, `validation_report.json`, `source_reaudit.json` | Reproducible typed results and limitations |

## Integration details

Keep `graph.py`, `typed_routes.py`, `bridge.py` in Core. Use `v226/` as additive contract namespace. The old root `formula_registry.json`, `formula_engine.py`, `formula_contracts.json` remain compatible and unmodified. Existing `stress_cases.jsonl` becomes development/regression only, never a training set. New `independent` fixtures must be frozen before Core evaluation; do not use gold or raw questions to tune aliases, formulas or router. If iterating after looking at results, classify them as development and generate a fresh evaluation set. They are synthetic template-family tests, not a competition holdout or human-authored independent source.

### Numeric expression AST

```json
{"op":"div","args":[{"op":"add","args":[{"var":"payload"},{"var":"overhead"}]},{"var":"rate"}]}
```

`frame_time` inputs are canonical bits and bit/s; result is seconds. AST constants are exact integer strings. All operators and arities listed in compiler_policy. Construct SymPy objects only via whitelisted constructors; never `eval`, `exec`, `sympify(raw_question)` or dynamically generated Python. Domain predicates are **partial**, not replacements for the reference engine. Call typed validation first, including integer bounds, protocol conditions and specialized bit/array constraints. No arbitrary exponent expansion. Non-AST operations use fixed allowlisted reference ID, never convert prose to code. Byte-count expressions operate in declared byte coordinates; use explicit graph adapters, not silent unit casting.

### Reference examples (not production Core)

```python
from fractions import Fraction
from v226_reference import evaluate, inverse, records
r = evaluate('frame_time', {'payload':[43,'byte'], 'overhead':[17,'byte'], 'rate':[400,'kbit/s']})
assert r['exact_fraction'] == '3/2500'
assert not r['automatic_answer_allowed']
x = inverse('frame_time','rate',{'payload':[43,'byte'],'overhead':[17,'byte']},Fraction(3,2500))
assert x == [400000,'bit/s']
# Hertz is NOT baud unless a separately validated clock/symbol relation is present.
# MB/s is 8× Mb/s. SNR dB is not a linear ratio. Preserve zero-leading bit strings.
```

### Condition semantics

Bind raw spans and scope before evaluating typed constraints. `PASS` validates the specific supplied condition only; it is not proof of correct semantic extraction. Missing applicability, missing slots, unknown relationships or unresolved source conflict -> `UNKNOWN`. Contradictory values or violated applicable condition -> `FAIL`. A false prerequisite means the constraint is not applicable, not a negative conclusion about the target. For Z3, lower only supported Boolean/comparison/rational/integer operations; transcendental/nonlinear unsupported cases use reference execution or abstain. There is no closed-world assumption. No inverse or transitive relationship inference unless explicitly verified in the same scope. Four contradiction edges preserve both claims, not select a winner.

### Graph and answer matching

Each edge declares source/target semantic kinds, adapter and scope requirement. `byte_count_to_bits` multiplies by eight only for the same raw frame; UART wire bits use separate bits-per-character adapter. No implicit zero delays. `snr_db_capacity` requires noisy-channel scope and linear power SNR conversion. Strict CSMA bounds are not inclusive maxima. Graph templates are validated as DAGs but not executed by Core here. Core must reject cycles, cross-object unproven joins, unsupported operations, invalid inverses, and ambiguous option matches. Inverse transforms require finite real unique solution, nonzero divisor and forward replay. Rounding must be explicitly justified. Keep automatic-answer flag false until e2e approval and baseline regression gate.

### Source review

PDF 271 pages, SHA256 matches original file. All 1,660 cells reconciled with prior ledger (650 independent numeric reference + 1,010 subsequent source readings); 1,475 exact normalized matches, 104 format-equivalent, 81 derived/uncertain/conflicting. Activation flags additionally include 2 cells with prior source warning, total 83. New direct visual re-check: PDF p87 damaged glyph remains UNKNOWN; PDF p129 Fig. 3.11 dashed ASIC boundary, localized **figure region** (not edge-specific box) only. No claim of new blind glyph-by-glyph review. For diagram relations with missing regions, preserve null; 164 assets have no new explicit relationship records. No auto answer using source conflict, merged/blank cell or unverified geometry.

## Validation commands

```sh
python verify_package.py
python -m unittest discover -v
python stress_suite.py
python independent_suite.py
```

Reference tests use SymPy, NetworkX and jsonschema (see exact versions in validation report). Standard library reference engine remains unchanged. Pint, Z3, Pydantic, RapidFuzz and Hypothesis lowering/execution are Core responsibilities; not tested here. 32 unit test methods, 2,100 prior typed development fixtures, 2,100 new typed reference fixtures pass. Raw fixture answer labels were checked for internal numerical consistency, but **Core raw recognition/answer matching/graph execution not evaluated**. 750 new cases are annotated expected abstentions, including 300 option-ambiguity/no-match cases whose actual abstention requires Core. Do not report these as production accuracy, coverage or wrong override rate.

## Core activation checklist

1. Validate schema version and SHA256; load only raw test input for inference, gold after prediction.
2. Compile typed IR, preserve exact scope/unit/span. Keep all existing FT3 and RAG baseline paths.
3. Start in shadow, measure per-family raw parse/recognition, slot correctness, constraints, inverse and graph replay; verify unique exact answer match. Log missing/mismatched evidence and fallback.
4. Test every activated family on fresh raw input; record wrong override/false activation, coverage, abstention and latency. Compare with baseline using identical protocol. Never activate an unsupported formula solely because AST arithmetic passes.
5. Freeze config before actual holdout; no model/architecture modifications from this handoff.
