# AI4Industry v226 DEV2.0 — Text Evidence & Open-world Verification

Development candidate. Base: DEV1.3 cumulative + DEV1.4 guarded delta; apply this delta last. Includes Colab Z3 patch (QF_LRA, 100 ms) and compiler warmup patch. CALC guard unchanged.

- `AI4I_V226_MODE=guard` enables the previously tested CALC guard. `AI4I_V226_PLANNER=off`.
- `AI4I_V226_TEXT_MODE=off` default: no text changes. `shadow`: evidence-only trace, no answer mutation. `assist`: experimental source-bound context augmentation of the native prompt (up to 900 chars, 4 records), no explicit extra generation call. Native prompt hook may be unavailable; then baseline is retained and QA fails activation gate.
- Indexed 213 facts, 140 relations, 1660 table cells, 187 diagram records, 319 constraints. Relation queries use NetworkX direct edges, no implicit transitivity/inverse. Missing scope, condition or binding -> UNKNOWN. Raw option states are UNKNOWN unless separately verified; typed option verifier is NOT raw entailment. Table coordinate lookup is not proof of applicability. Diagram references require bound asset, no new Vision inference. Existing RAG/Vision retained.
- All source-issue pages conservatively excluded from assist context; flagged cells, blanks, conflicts excluded. Evidence relevance is lexical and does not constitute truth. Option permutation does not affect packet rank.
- Local tests: 10/10 text contract tests, 57/57 source-led top-4 retrieval, 450/450 guarded CALC mutations; simulated binding/prompt/service for local tests. Pint/Z3/Hypothesis unavailable locally; native/GPU regression required. The source-led tests are not held-out accuracy.
- Fresh Drive QA notebook reuses the same cached base if present; runs CPU gate and compares text off vs assist on 12 new developer cases, replays previous 22 guard cases with assist. Checkpoint by case to Drive. No Docker push required.
- Do not enable assist in release until GPU comparison and wider regression pass. No extra training, no benchmark/holdout tuning, no automatic text answer overrides.
