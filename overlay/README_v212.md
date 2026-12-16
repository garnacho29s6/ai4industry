# AI4Industry v2.10.2 Competitive Revised (experimental)

Preserves FTReady runtime, FT3 epoch 2 adapter and v2.9 frozen baseline. Install only in a fresh Python process using `v212_overlay.py`; do not patch the production release in place. No training or new downloads beyond the existing notebook setup. The bundled source contains all overlay dependencies; not a standalone model/runtime.

## Changes
- Remove the blanket 64-token R1/160-token CALC cap. Original caps for all non-direct requests in the default modes, including image requests, MA, TF, CALC and original retry routes.
- R3 direct answer cap 24 only for short positive text SC questions with four distinct options, no visual evidence and conservative exclusions. Strict single FINAL line parsed under both original and R3 conditions. Retry original route only on invalid output, not merely reaching cap. Both attempt token counts and timings are added.
- 128-token budget is an isolated text-only experiment, not enabled by default. Explicit TF label contradiction is logged in a shadow-only variant; no automatic answer flips or second inference. Existing complete-line stopping unchanged (already implemented in runtime).
- Combine v210 KB and v211 verified formula graph with 14 additional full-statement natural-language grammar patterns; strict units, unique exact option match, missing/ambiguous/extra data fallback. No additional verified formula records, no fuzzy nearest-option guesses. Full source-wide KB and general unrestricted equation solver remain incomplete.
- Vision and RAG modifications remain isolated variants, not default.

## Modes
| mode | enabled beyond v29 |
|---|---|
| v212_speed (default notebook) | all verified knowledge + broader positive text direct |
| v212_balanced | all verified knowledge + factual direct |
| v212_knowledge | all verified knowledge only |
| v212_direct | narrow direct, baseline knowledge |
| v212_direct_wide | factual direct, baseline knowledge |
| v212_direct_text | broader positive text direct, baseline knowledge |
| v212_budget128 | bounded text-only 128 cap (no direct) |
| v212_shadow | new knowledge candidates logged, baseline answers |
| v212_consistency | log explicit conflicting labels, no retry |
| v212_vision | prior experimental visual gate |
| v212_rag | prior experimental context compression |
| v29_combined | frozen baseline |

Run the notebook with the same Drive files used successfully by v210, T4, NF4-FP16, FT3 epoch 2. Default `RUN_NAME=ft3_ep2_v212_speed_01`, `MODES=['examsim170']`; set a new name when changing configuration. `CPU_ONLY` is automatically selected when no GPU is available. All CPU tests and actual runtime hook checks precede GPU execution. Optional `bq07` and `final` support unchanged. Keep independent final benchmark locked until development decisions complete.

Local CPU validation on the older handoff runtime: 138 unittest cases total (26+21+4+51+36), mock integration tests include multiple routing scenarios. Actual FTReady on Drive checked at notebook runtime. ExamSim170 CPU regression: 14/14 existing deterministic hits, zero new deterministic hits. Router candidates 3 narrow, 6 factual, 13 broader (using v29 visual traces); not a measurement of model accuracy or actual direct attempts. No GPU test yet. Do not claim speedup or generalization from this audit. Arena is replay from measured per-question predictions, not live BTC matches.

Expected output: `MyDrive/AI4Industry/experiments/ft3_ep2_v212_speed_01/AI4Industry_v212_results.zip`. Compare to v29 paired results; accept only if accuracy and latency actually improve enough for contest. If direct degrades, rerun `v212_balanced` or `v212_knowledge`, or keep v29.
