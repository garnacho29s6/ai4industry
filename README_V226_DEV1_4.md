# DEV1.4 Guarded CALC (development, opt-in)
- Requires cumulative DEV1.3 and its compatible pinned v225.2 base. Colab Z3 fix included.
- New native path: existing solver and timing solver first; only on unsupported; `AI4I_V226_MODE=guard` opt-in, `AI4I_V226_PLANNER=off`. Default remains off.
- Five scalar forward formula families + one composed delay graph, exact AST/reference replay, source binding, exact option matching, bounded 80 ms soft budget. No gold in inference code. Other families remain advisory/legacy.
- Local CPU: 450 template-family mutations, 8 known CALC replay, existing 600+460 mutation regression. Not independent, not GPU accuracy. Local Pint/Z3/Hypothesis unavailable; mandatory runtime gate.
- `resume_guard_colab.py` assumes previous successful Drive Direct QA session/rootfs and completed off.jsonl. Runs CPU tests/native chain before GPU; reuses prior baseline, no reinstall; checkpoint by question. No new Docker image. If runtime gone, use new preparation (not included here).
