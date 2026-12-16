# DEV2.9.5 — Generalized Knowledge Planner

Source-only CPU experiment, additive to DEV2.9.4. No existing archive member, production manifest, runtime model, source KB or earlier test is edited. No FTReady or GPU required. FreshHoldout60, ExamSim170 and HardBench100 are not accessed. Do not promote based on this result.

## Architecture

- `tests/dev295/ontology295.py`: enumerate every numeric-property group from `Knowledge.properties`, map 25 exact canonical attribute IDs to typed signatures, and extend the full-consumption Vietnamese property grammar. 93 distinct attribute IDs / 202 groups are inventoried, including unsupported groups. Preserve property head, object, direction, mode, qualifier, aggregate and field. The six earlier typed signatures remain. Exact source aliases are still supported; no fuzzy entailment. `CAN identifier width` is linked only in the entity's explicit context. VCM receiver ranges are kept distinct from table VCM/VOC attributes.
- `generalized295.py`: link entity and attribute **before** reading proposed numerical values, require exactly one compatible scoped group with explicit condition fragments, validate all group records and their semantic dimensions; an untyped or unbound record blocks the group. Use the existing Universal Symbolic Engine and graph-bound evidence routes. Every option must be PASS/FAIL, never treat UNKNOWN as false. Preserve SC/MA cardinality, polarity, units and source provenance. Return advisory only, no service integration. Legacy parser templates are deliberately bounded; arbitrary natural language, TF, compound propositions, relations, diagrams and formula planning are not newly supported here.
- `challenge.json`: 48 same-author source-led challenges (24 positive, 24 required abstentions), fixed SHA256 before implementing ontology295/generalized295. This is a pre-implementation frozen development challenge, **not** an independently authored holdout. No labels, values or record IDs from these fixtures are consumed by the linker. The 58 old cases are a separate regression.
- `eval295.py`: compare DEV2.9.4 and DEV2.9.5 on the same 48, verify attribute ID and evidence IDs, audit the entire numeric catalogue, generate one canonical record-led reachability probe for each complete source group, export navigation-only cards. These generated probes are not independent exam questions. All-block binding is simulated from the verified source bank, not real FTReady runtime binding. No E5/BGE live inference or replay needed for this phase.
- `test_dev295.py`: locked challenge, historical 58, source group sweep, permutations/polarity, missing sources, condition injection, budgets, numeric semantics, ambiguity, malformed input, non-unique proofs and incorrect scope.

## Local observations

- KB 213 facts, 73 typed numeric records, 44 eligible typed records. 25 mapped attribute IDs; 39 complete usable groups / 23 attribute IDs / 41 records / 9 entities. Three table groups have a typed positive endpoint but an untyped negative endpoint; they stay blocked. No negative endpoint is guessed or silently omitted. Remaining properties are catalogued but not upgraded. The 140 relationships, 1660 table cells, and 319 constraints remain unchanged; this is not a new universal natural-language relationship or formula compiler.
- Same 48 source-led challenge: prior 4/24 positive, 24/24 abstain; new 24/24 positive, 24/24 abstain. Zero wrong answer candidates, wrong accepted links or wrong accepted evidence IDs. Historical 38 accepted positives + 20 mandatory abstentions remain correct. Record-led sweep 39/39. 68 new permutation/polarity variants; 75 missing-binding/unknown-context/zero-budget variants; 24 negative permutations.
- Source `Data-AI4I-Hackathon.pdf` SHA256 matches existing source identity. No source facts changed or newly mined. Local environment lacks Pint, Z3 and Hypothesis; the existing exact Fraction path was exercised. No GPU or production claims.

## Run locally or Colab CPU

From extracted project root, with existing Python deps (`networkx`, `pydantic>=2`, `sympy`, etc.; optional Pint/Z3):

```sh
python tools/verify_source.py
PYTHONPATH=overlay:tests/dev29:tests/dev294:tests/dev295 python tests/dev295/test_dev295.py
PYTHONPATH=overlay:tests/dev29:tests/dev294:tests/dev295 python tests/dev295/eval295.py --out /path/to/report
```

Source check materializes and verifies 140 evidence images before bank verification. No model downloads or runtime cache required. CPU notebook uses the current interpreter and does not install or change packages automatically. Exit 2 means evaluation gate failed; 1 means execution failure. Existing production remains untouched.

## Next gate: independent challenge, then optional neural navigation and integration

Give an independent author the original PDF or reviewed KB and abstract planner capability specification, not `challenge.json`, model outputs, accepted grammar or examples. Freeze new questions + independent evidence-based adjudication + exact source pages before inspecting results. Separate new paraphrases and unsupported/ambiguous compounds, vary natural question structures, scope/units, and include relation/diagram questions as out-of-scope controls. Track precision among accepted candidates, coverage among eligible questions, wrong semantic links, wrong source bindings, abstentions and latency. Do not adjust rules or thresholds against that evaluation and call it holdout; if revised, use a fresh holdout. Keep FreshHoldout60 untouched until a frozen production candidate exists. Encoder navigation may retrieve unknown attribute candidates, but similarity is never proof and the new navigation catalogue has no auto-answer authorization. A native/shadow integration and independent production regression are separate future work, not part of DEV2.9.5.
