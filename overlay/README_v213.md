# v2.10.3 — Generation acceleration (experimental)

Use v212_speed as frozen fallback. The measured v212 T4 run had 169/170 correct, mean 6.35s, generation 1053.08s of 1079.87s total. 81 non-visual R1 text cases (13 already direct). No GPU measurement for this overlay yet.

## Variants
- v213_speed (default canary): existing KB + 9 strict grammar additions, widened direct SC/binary TF, short R1 prompt (6 words), full original R1 cap; original vision/CALC/OWC.
- v213_direct: direct expansion only, same KB additions.
- v213_short: short R1 including old direct candidates; useful isolation, not cumulative with v212 direct.
- v213_race: aggressive direct for all non-visual R1 SC/TF, including complex text; experiment only, do not release without independent verification. No forced small cap on R1.
- v213_knowledge: grammar only (does not include prior direct router).
- v213_baseline: exact v212_speed routing and KB, new identity only.
- v213_profile: v212_speed plus optional HF streamer callback timing. TTFT and decode times include callback/synchronization overhead, not a pure GPU kernel measurement. Do not compare profile latency as release latency.
- v212_speed: prior measured fallback.

Direct uses existing 24-token cap for the old eligible set and the original R3 cap for newly eligible text. Retry only if invalid format, subject to deadline; record both attempts in latency/token totals. Valid answer at cap is not retried. Short reasoning uses original R1 cap/stopping logic and temporarily binds a cloned input method within the runtime request lock, then restores it even on failure. No changes to weights, RAG, image selection, parser or precision. No question-ID or answer-key logic in inference. Nine new full-match grammar patterns reuse previously verified relations, not nine new formulas. Unsupported or ambiguous tasks fall through to base inference.

## Persistent CLI
Extract overlay into a separate directory; set PYTHONPATH to verified runtime root and overlay. In runtime root, use:
```
python /path/to/overlay/competition_v213.py --mode v212_speed --adapter /path/to/epoch_2
```
One engine is instantiated and warmed before READY. Each input line invokes only `predict_raw_with_trace`; original FTReady parser and formatting are retained. If raw method explicitly supports `tii_mode`, set guard; otherwise report runtime parser default. Use `/exit` to quit. Default is measured v212, not untested v213. After validating new variant, pass `--mode v213_speed`. Quick mode compatibility must be tested on actual FTReady; handoff parser is older. No webcam/OCR/new UI. The launcher is not the final offline release bundle (weights, runtime, indexes must be provided separately). No network requests during predictions; base runtime offline environment.

## Validation
CPU checks on local handoff: 138 legacy + 36 added tests, prior 14/14 fast paths preserved, no new ExamSim hit, 23 direct and 58 short candidates with recorded vision trace. These counts are eligibility only. Colab verifies actual runtime hash/adapter and runs all gates. `v213_speed` first, then choose ablation or race only if worthwhile. ExamSim is development/regression, never independent holdout. Final independent set must be locked and evaluated once. User must check model accuracy, mean, p50, p95, retry, and actual quick format on FTReady before selection. No L40S extrapolation is a measured result.
