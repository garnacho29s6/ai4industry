# DEV4.0 + DEV4.1 — reference-figure reasoning and inference optimization trial

Base: DEV3.4.1 plus DEV3.4.2 host-only gold normalization patch. Existing production manifest, native TEXT/CALC, baseline VLM and checkpoints are unchanged. `dev40_service:app` is an opt-in entrypoint. Default DEV40 mode is shadow; explicit `AI4I_DEV40_MODE=trial` permits a source-bound figure answer only after the proof gate and native parser/formatter check. `off` disables it. No request can supply its own proof, binding or mode. A parser exception trips a circuit breaker; fallback remains the DEV3.4 pipeline. Production service entrypoint remains unchanged.

## Source evidence
- 79 original visual relationship records, 23 figures and 23 original PDF pages; 77 accepted for figure-scoped review, two driver relations on Hình 3.22 quarantined because explicit links are not unambiguous. This is not independent review or edge-level localization.
- Each figure has a crop of the original PDF with a normalized page rectangle and SHA256, pinned to the original PDF SHA and original relationship JSON. Runtime verifies a known reference variant's actual bytes once, and only accepts assets bound to the pinned FTReady manifest. The crop is evidence, not a newly generated image or a VLM input. Source crops and rules are separate from tests.
- Supported grammar: explicit `Theo Hình x.y, ...` or `Trong Hình x.y, ...`; typed fixed values and depicted layer, strict figure-scoped propositions (including explicit negation, AND/OR with known atoms), option-wise proofs, depicted port-2 forwarding, CAN Data Frame sums from SOF through EOF excluding stuffing/interframe for 0–8 bytes. No transitive inference, no inference from absence, no generalized claims. Arbitrary user photos/diagrams, other figures or unconstrained paraphrase fall back. No new OCR/VLM checkpoint.

## Optimization
One startup source verification and an indexed lookup; no per-question PDF decode, embedding, extra model calls or answer cache. Visual trial can bypass VLM entirely for exact, verified source-figure cases. Nonvisual requests skip the visual planner. Existing Qwen and embedding encoder remain resident as before. No new BGE/Vi-MRC. No quantization, arbitrary image resizing, model replacement, or forced GPU memory clearing; no accuracy claim for unknown images. Runner measures paired end-to-end latency, returned visual-token counts, PyTorch process peak allocated/reserved, and nvidia-smi snapshot. A30 hardware/actual peak and independent holdout remain untested locally.

## Local checks
`python tools/verify_source.py`
`python tests/dev40/test_dev40.py`
`python tests/dev40/eval40.py --out /tmp/dev40 --replay /path/to/v226-dev341-trial-rescored.zip`
The replay file is optional; when supplied, it is the previous corrected GPU report. The visual QA is source-led; binding and native parser are mocked on CPU. No FreshHoldout60 data accessed.

## GPU
Upload full ZIP to `MyDrive/AI4Industry/uploads`; open DEV4 GPU Drive Lite notebook and run 3 cells. Default quick mode: 54 previous HTTP regression questions and 27 paired visual HTTP cases, 362 previous proof-only, 12 old adversarial audits and 219 visual proof-only. Set `QUICK_TEXT_REGRESSION=False` for full 94 old HTTP questions + 27 visual. Same one pinned FTReady runtime as DEV3.4.1; reuses existing cache if present; no extra encoder download. QA-only endpoints localhost and explicit opt-in. Quality gate requires no wrong verified visual responses and no visual proof failures. Missing bound assets are reported explicitly. Exit 2 is a quality-gate failure, not necessarily a runtime failure. Do not enable trial by default for deployment before independent assessment.
