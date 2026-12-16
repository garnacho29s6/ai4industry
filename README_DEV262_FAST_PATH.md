# DEV2.6.2 — Verified Fast Path + Reader Evidence Audit

Base: DEV2.6.1 Expert Repair. No new training, no visual changes. Experimental QA only.

## Native path
`AI4I_V226_PLAN_FAST=guard` enables additional fully consumed Vietnamese engineering-note grammars inside the existing guarded native candidate. Legacy decisions and original Guarded CALC retain precedence. Five forward families: frame time, bit time, one-way propagation, Nyquist, Shannon (explicit linear power ratio). No promotion of heuristic planner proposals, no Qwen score required for these exact grammar matches. Any unknown clause, missing evidence binding, ambiguous unit/option, condition failure or 80 ms timeout falls back. Disabled by default. Grammar coverage is limited, not arbitrary Vietnamese prose. The graph planner and ambiguous selection remain experimental.

## Reader
Only Vi-MRC is prepared and evaluated in this QA; both NLI experts are off. Reader runs in a separate process after Qwen exits, on the captured context, never overrides native answers. `reader_proof.py` compares exact, same-scope, runtime-bound equality statement skeletons, one typed quantity, no partial sentence, with exact unit conversion; other claims abstain. It is advisory because OCR text matching is not independent human review. No assumption that thresholds/inequalities or paraphrases are equivalent. No claim that the RS-422 question is solved. Does not yet put a reader on the live request path.

## QA
54 known cases + parity repeat, one resident Qwen server, native parser off/on precedence checks on diagnostics, 250 generated engineering-note mutations, old 450 CALC mutations, old TEXT/table gates. Report actual native activation coverage and HTTP times, total/p50, missing/unexpected activations, regression relative to the historical 53/54 (known development error cf-source-02), independent reader coverage, numeric audit, reader checkpoint count, and worker latency. Historical comparison only, not same-run baseline latency and not holdout. Local tests use mocked binding and reader evidence; real FTReady native preflight/GPU remain to be executed. Do not promote without independent held-out evaluation.

Drive Lite: upload this source ZIP to AI4Industry/uploads and run the matching notebook. Production Docker image unchanged. No need to run the previous All Experts notebook again.
