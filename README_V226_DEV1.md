# AI4Industry v226-dev1 — Adaptive Neuro-Symbolic Reasoning Compiler

**Development candidate, NOT competition final.** Cumulative from v225.3 Reviewed; pinned Docker base v225.2 (`sha256:0a0903284d0c22f2d44bade0545d45b1d45ce528637166ac699e273d61a82af0`). No model, adapter, original RAG, native generation, parser, old verified solver, UI, or FullBook v2 data changes. No new gold/benchmark inputs used in authoring the compiler. Original QA files are kept outside the deployed image.

## What exists now

`overlay/fullbook/compiler/` extends the existing FullBook module (rather than replacing the original `typed_routes`, `graph`, `bridge`).

- `ir.py`: strict Pydantic 2 schema, exact canonical rational numbers and normalized-source offsets. Slot values re-parsed against source span, no option-derived inputs, duplicate/overlapping spans rejected. Offsets refer to matching text, not raw OCR pixels.
- `recognition.py`: 13 formula families in controlled natural named-clause grammar, 6 prose templates spanning 5 families, broad semantic aliases, target-first extraction and inverse targets. Reuses original timing parser and all 82 explicit reference IDs; 82 metadata records searchable by lexical overlap/RapidFuzz. No claim of unconstrained Vietnamese semantic coverage. Multiple objects or unbound clauses are rejected rather than guessed. Fuzzy scores are only diagnostic, never permission to execute.
- `units.py`: exact Fraction unit semantics with an optional Pint independent physical conversion cross-check; Hz vs baud vs bit/s, dB vs linear ratio remain distinct. Locale ambiguity rejects. Pint is mandatory in Docker QA, unavailable in local environment.
- `symbolic.py`: 10 registered equation families, precompiled SymPy inverses, no per-request solve() or arbitrary expression evaluation. Forward substitution checked by reference engine; integer and domain guards. Not every inverse is automatically applicable; external caller must confirm constraints.
- `registry.py`, `constraints.py`: allowlisted reference calls; PASS/FAIL/UNKNOWN conjunction and disjunction; Z3 rational linear entailment adapter, bounded total solver budget, inconsistent facts -> UNKNOWN. Z3 not needed for simple exact arithmetic; not yet connected to v3 constraints.
- `graph.py`: bounded NetworkX DAG executor, typed and same-entity references, explicit condition gate, max 12 nodes/depth 6, reject cycles, unused values and missing references. 14 registered operations; one raw multi-step controlled path for serialization+propagation+other delays, plus the seven pre-existing protocol plans remain available. No arbitrary graph search or unbounded solver. Approximate upstream nodes cannot yield an exact answer claim.
- `matching.py`: exact SI matching, no closest-option heuristic, duplicate values or unknown option -> abstain. Rounding needs explicit tolerance; natural path does not enable approximate matching. SC/MA/TF structured option verification, MA native minimum two; natural raw MA/TF extraction remains baseline.
- `knowledge.py`: read-only exact table/fact/diagram interface, directional multi-edge graphs, source and scope checks, explicit negative edges, open-world semantics. Typed proposition verifier and per-asset diagram relation container with normalized boxes. **No actual new v3 edges or visual parsing model yet.**
- `runtime.py`: bounded adaptive shadow path, no extra Qwen inference. Only logs advisory predictions; never alters baseline. Default **off**. `shadow` skips existing calculation answers; `compare_all` also checks existing calculation answers and runs advisory retrieval. Neither mode has permission to override. `Service` warms compiler when opted in; exceptions caught and original HTTP contract retained.

## Run locally (if exact merged source already available)

```bash
export PYTHONPATH=overlay:image_app:tests
python tests/test_v226_compiler.py
python tests/test_v226_service.py
python tests/test_v226_properties.py
```

The cumulative patch includes overlay manifest for 214 files. If using local source, merge original v225 source, v225.2 metadata patch, then this cumulative patch; run `python tests/materialize_reviewed_evidence.py` to reconstruct original 140 images. The full FTReady runtime is NOT included. Verify `python -c 'from release_v215 import check_overlay; print(len(check_overlay()))'`. The small delta requires the Reviewed v225.3 cumulative patch already installed. Neither zip contains model weights.

## Deployment and development QA

No need to build now while Knowledge v3.0 is pending. If desired, GitHub Actions `AI4Industry v226 Dev1 CPU Gate` is manual only. It builds from pinned v225.2, preserves pre-existing Python distribution versions (fails if a dependency upgrade would mutate them), installs libraries in build, verifies offline native FTReady and original QA, runs new tests in a separate QA image with Hypothesis, and records resolved dependencies. Default does not publish; explicit `publish_dev` uses only development tag `garnacho29s6/ai4industry:v226-dev1`. No final Compose produced. Do not run previous v225.3 workflow from this merged tree; use v226 workflow only.

Runtime flags in testing:
- `AI4I_V226_MODE=off`: default, no compiler warmup or request execution.
- `AI4I_V226_MODE=shadow`: compare only non-calculation baseline cases.
- `AI4I_V226_MODE=compare_all`: broader diagnostics (extra CPU time, not competition mode).

A compiler timeout is checked between bounded stages and before returning, not a hard preemptive kill of arbitrary Python code. SymPy solving is at warmup, graph bounded, Z3 native timeout, typed data restricted. Existing FullBook shadow overhead is separate. Do not treat CPU probe time as end-to-end latency. GPU/A30/L40S not tested here. Final promotion should be per formula and measured against locked regression data, with zero wrong overrides on that suite; no promotion mode included in dev1.

## Research mapping and remaining work

Faithful CoT/FinQA -> typed IR and allowlisted operations; Physics Reasoner -> lexical formula shortlist; FormulaReasoning -> source-linked quantity extraction; SciAgent/PAL -> registry and deterministic backend; Inter-GPS/Logic-LM -> domain conditions; Inter-GPS/RoG -> bounded DAG; Adaptive-RAG -> optional paths preserving old router; ProofWriter -> open-world option semantics; AI2D -> diagram graph representation; GSM-Symbolic -> independent parameter/unit/option mutations. These are architecture-inspired implementations, not reproductions of papers or external systems.

Pending: v3 metadata/Constraint/Relationship/Diagram banks and schema mapping; semantic planner with Qwen (no additional inference yet), generalized multi-object binding and graph path search, natural MA/TF proposition extraction, verified diagram parse, independent v3 stress suite, actual native FTReady/Docker GPU, end-to-end regression/ablation, dependency resolution/locking, latency on GPU shared environment. **No automatic solver promotion before these gates.** Current raw route subset is deliberately conservative; unsupported forms go to unchanged baseline. Existing 82 explicit reference operations are not 82 production natural-language solvers.

Local results: `tests/v226_validation_local.json`. Pint, Z3, Hypothesis could not be installed because this container has no PyPI network; their runtime checks are pending CI. SymPy, NetworkX, Pydantic and RapidFuzz tested locally. Existing FullBook v2 evidence and 1,010 not independently re-transcribed cells remain unchanged.
