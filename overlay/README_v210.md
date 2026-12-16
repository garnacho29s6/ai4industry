# AI4Industry v2.10 Experimental — Competitive Optimization

## Run on Colab
Open `AI4Industry_v210_Competitive.ipynb`, select GPU (T4 is sufficient), Run all. It reuses the exact Drive files and verified environment from the v2.9 notebook. No need to upload the source ZIP when running the notebook (it embeds it). Do not overwrite the old v2.9 experiment directory.

Default: FT3 epoch 2, `v210_balanced`, ExamSim170, NF4-FP16, fixed512, TII guard. Outputs: `MyDrive/AI4Industry/experiments/ft3_ep2_v210_balanced_01/AI4Industry_v210_results.zip`. Backup: `MyDrive/AI4Industry/backups/v29_frozen/` (source and identity references, measured ZIP if on Drive). Runtime and adapter remain in original locations, not duplicated.

## Variants
| Variant | Enabled changes |
| --- | --- |
| v29_combined | Exact previous v2.9 overlay |
| v210_knowledge | Six verified formulas, four scoped facts; preserves all v2.9 results when v2.9 candidate is not unsupported |
| v210_budget | R1 cap 64, CALC cap 160; OWC remains original; retry with original cap for invalid or capped answer |
| v210_direct | Wider positive factual SC routing, R3 24 token maximum (unless original cap is smaller), strict output, original fallback |
| v210_speed | Budget + wider direct + strict complete-line stop + explicit label consistency |
| v210_balanced | Knowledge + budget + conservative direct + complete-line stop + explicit label consistency |
| v210_vision | v2.9 conservative incidental-image suppression; experimental |
| v210_rag | Narrow direct-eligible text context cap 850 instead of 1200; experimental |
| v210_all | Balanced + vision and RAG experiments |

Use a different RUN_NAME for a changed configuration. Start with balanced, then test speed, knowledge, or individual ablations if results justify it. Selective vision and RAG off by default. Budget is a ceiling not expected output length. The stopping logic retains original deadline and complete-line behavior; never stop after a partially generated multi-answer list. Retries are included in time and token accounting.

`MODES=['bq07']` runs HardBench100 if original runner is already uploaded. `MODES=['final']`, `FINAL_BENCH='/content/drive/MyDrive/...zip'` runs a separately curated independent benchmark in the same runner schema; not bundled. Do not select a profile or modify KB based on final results. ExamSim170 is a development/regression set, not independent. For final deployment prefer NF4-FP16 unless an alternative has been verified on the relevant GPU. Optional precision setting changes experiment identity. No L40S timing is measured.

## Knowledge
`knowledge.json` + `knowledge_engine.py` are unchanged v2.9. `verified_formulas.json`, `verified_facts.json` add six and four records, respectively. Source PDF page numbers are 1-based, linked to original OCR block IDs. `symbol_registry.json` contains 48 scoped mappings: no single global meaning of n, c, etc. `formula_inventory.json` is a candidate inventory produced from 1,630 OCR blocks (254 mapped PDF pages, 79 candidate blocks). It is non-executable and not a full verified formula extraction. New parser accepts a strict fully consumed grammar with explicit formula scope, given data and units, and exact option matching. Supports inverses for Nyquist/Shannon bandwidth and common-mode voltage components; v2.9 bounded backward chaining preserved. No general equation CAS. No nearest-option guessing. Rounding only when explicit and implemented. New fact matches are intentionally narrow. No new tables or diagrams were verified in this increment. No model training. No use of FT4 or holdout in the new KB. All new formulas/facts sourced from visually inspected pages 84, 99, 117, 118, 245. No model answers used as KB evidence.

## Verification
Local handoff runtime (not the actual Drive FTReady ZIP): 26 existing v2.9 tests, 21 v2.10 tests, 4 mock generation integration tests. Local parser audit 170/170. CPU candidate gate: old hits 14/14 correct; new extension hits 0, conservative direct eligible 3, wider direct eligible 15. The current extension grammar is narrow and does not establish more coverage on ExamSim170. Actual FTReady integration and GPU results still need Colab. The notebook verifies the exact release hashes and generation hook before running. If FTReady hook differs, stop and keep v2.9 rather than silently applying a different path. The remaining v2.9 TF error has consistent leading and final labels but inconsistent semantic reasoning; explicit-label consistency check alone does not fix it. No claims of v2.10 accuracy or latency improvement yet.

## Arena
`arena.py` replays measured sequential warm request times in 2,000 seeded 5-question samples (distinct within each trial) and reports consecutive groups of five as well. No networking, inter-question delays, or match-specific cache resets. It is a statistical replay, not a live match protocol. Does not guess winner without scoring rules. Cold startup/warmup remain in runner report. `paired.py` compares to previous measured v2.9 if protocol matches, using actual raw-input hash rather than ZIP byte hash (repack timestamps may differ); latency comparison meaningful only on comparable hardware. A live competition harness requires the BTC protocol.

## Runtime integration (after GPU validation)
Extract the overlay sources next to but outside the exact FTReady runtime. On Python path, import `v210_overlay`, call `install('v210_balanced')` before constructing `ai4industry.AI4Industry` (or `from ai4industry.engine import AI4Industry`). Run offline with the prepared weights/indexes and pinned adapter. `install('v29_combined')` is the old overlay; use a fresh process to switch profiles. Do not deploy experimental all mode without a regression check. This package does not contain the model, adapter or actual FTReady runtime binary.
