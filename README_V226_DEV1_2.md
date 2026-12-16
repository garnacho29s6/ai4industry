# AI4Industry v226 DEV1.2 — Semantic Recognition & Scoped Execution

Development candidate, cumulative over v225.2 pinned image and DEV1.1/K3.1. Not a production authorization. AI4I_V226_MODE=off by default; shadow only, no answer override or extra Qwen inference. Model, FT3 Epoch 2, baseline RAG and UI retained. The workflow `AI4Industry v226 Dev1.2 Semantic CPU Gate` defaults to no publication.

## Changes
- `semantic.py`: compositional typed role/target parsing, conservative Vietnamese accent aliases, complete clause consumption and target-first/target-last grammar.
- `protocol_specs.py`: additional protocol-specific numerical routes with typed contract validation and explicit guards. No benchmark IDs or answer lookup.
- `scopes.py`: only excludes separately stated auxiliary quantities when explicitly out of target scope; rejects ambiguous cross-object joins.
- `units.py`: exact fraction, decimal and information-unit handling; distinguishes baud from Hz, byte/bit and rate semantics; Pint adapter corrected.
- Reuses K3.1 registry (82 IDs) and reference engine/AST; explicit frame+propagation graph; inverse computations validated against forward expression. All existing review gates retained.

## Local QA (CPU, merged source; not native FTReady or GPU)
- 600 existing mutation cases pass. 460 new developer-generated mutation cases across 18 groups pass, plus 34 required abstention cases.
- 4/4 contract unit methods (6 supported graph templates); 1/1 mocked service isolation test; 10/10 executed compiler methods (2 skipped: Pint/Z3); JS syntax/UI contract pass.
- 259/259 production manifest entries verified on merged overlay.
- New 460 case CPU compiler probe P50 1.455 ms, P95 3.124 ms, P99 4.484 ms, max 7.710 ms.
- Handoff raw suite (2,100): now DEVELOPMENT/REGRESSION because inspected during implementation, not independent. 887/1,350 answerable cases correct candidates; 750/750 expected abstentions; 463 answerable fallback; 0 observed wrong candidates. Overall candidate coverage 42.24%. P50 1.334 ms, P95 3.014 ms, P99 4.951 ms, max 18.341 ms. No baseline accuracy/override comparison. Paraphrase and implicit multi-step groups still 0/150 each.
- Report and predictions in QA archive; gold/raw inputs remain separate and outside runtime.

## Remaining gates / limitations
Pint, Z3, Hypothesis unavailable locally; mandatory Docker QA still needed. No image built/pushed, no GPU benchmark or native FTReady E2E performed. Latency excludes OCR/Qwen and unavailable dependencies; bounds cooperative, not hard kill timeouts. Two K3.1 graph templates remain pending (MBP/deadline). General paraphrase, implicit multi-step and ambiguous entity binding remain unresolved. Explicit graph tests do not prove broad semantic graph planning. New tests are developer-generated, not blind. Next: bounded semantic planner on existing neural fallback, validated typed proposals and fresh frozen raw evaluation before any per-family promotion. DEV2 text reasoning deferred per user direction.

## Apply
Use cumulative patch alone, or apply delta on exact DEV1.1 K31 source. Retain paths, including .github. CPU workflow may be run to verify dependencies; no publication by default. Do not submit as final competition image before native/GPU gates. Keep v225.2 as known GPU-tested fallback.
