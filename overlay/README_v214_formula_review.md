# AI4Industry v2.10.4 — Formula Review integrated

This is an additive release of v2.10.4. No model weights, quantization, prompt/inference policy or Quick Mode parser are changed. Old v214 variants remain available. The review has screened all 123 OCR candidates and visually inspected their 57 referenced PDF pages. It is not a certification of all 271 pages or of every existing solver/table cell. Eight tables remain reference-only for this new overlay, two optics expressions remain quarantined. Source-derived formulas have scope, units and PDF page references; only 15 registered formula handlers are activated, with 16 exact grammars (RTU has two output units). Several are alternative routes for relations already known to the older KB, not 15 entirely new physical formulas. Nonmatching or ambiguous questions fall back to the baseline. Do not use inventory as an executable rule store.

## Colab
Upload `AI4Industry_v214_Formula_Review_Source.zip` to `MyDrive/AI4Industry/uploads/`. Open `AI4Industry_v214_Formula_Review.ipynb` and Run All. Default `v214_review_knowledge` preserves v212 inference, integrates v214 knowledge + reviewed formulas. If v213 GPU results justify its generation changes, use `v214_review_speed`. `v214_review_race` is experimental; `v214_review_shadow` exposes diagnostic candidates without accepting them. Set a fresh RUN_NAME for every changed configuration.

`REQUIRE_QUICK=True` checks actual FTReady comma Quick Mode before GPU. The locally mounted older CompetitionReady handoff lacks this syntax; 2 such tests skipped locally. If this gate fails, the underlying FTReady parser needs separate verification/fix. Set False only for a standard-format diagnostic benchmark; not certification of competition readiness.

Local checks: 217 legacy tests pass, 34 new pass, 2 Quick Mode tests skipped. CPU candidate audit ExamSim170: 17/17 prior hits preserved; zero new hits and zero incorrect deterministic answers. No GPU benchmark, no independent evaluation yet. New types verified on synthetic CPU test inputs, not proof of generalization. Actual runtime FTReady archive and FT3 epoch2 weights are on Drive, not mounted in local CPU environment.

## Persistent terminal launcher
From extracted FTReady project root, with overlay folder on PYTHONPATH:
```
PYTHONPATH="$PWD:/path/to/overlay" python /path/to/overlay/competition_v214_review.py --adapter /path/to/epoch_2 --mode v214_review_knowledge --precision nf4-fp16
```
Preserves the existing one-engine-per-process launcher. It initializes resources and warmup once, then accepts raw inputs until `/exit`. No new GUI or reload between questions. CPU integration checks only; GPU execution still to be verified on actual FTReady. Do not distribute test/benchmark data with final competition runtime.

## Audit artifacts
- `formula_review_123.json`: 123 dispositions, page references, source digest, page-mapping correction for b00587.
- `reviewed_formulas.json`: scoped new executable registry.
- `calc_formula_review.py`: exact rational arithmetic for the registered relations, domain checks and unique option matching; never evals expressions from OCR.
- `v214_review_overlay.py`: additive hook; preserves old v214 decisions, tries new formulas only on unsupported questions.
- `test_formula_review*.py`: unit/integration tests.
- `audit_formula_review.py`: development-only candidate regression audit.

Important caveats: printed optical expressions p123 remain quarantined; CSMA/CD approximate coefficient in p79 is inconsistent (0.66 vs 0.67), do not treat it as an exact universal constant; Modbus bit-length computation excludes UART framing only if explicit; classic CAN length excludes stuffing and interframe spacing; BEB probability is conditional on an initial collision of exactly two stations; RS-422/485 transition calculations require source load conditions. No silent corrections to textbook content.
