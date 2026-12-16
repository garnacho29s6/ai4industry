# DEV2.1.2 — Retrieval latency hotfix

GPU DEV2.1.1 (Tesla T4) produced AD instead of ABD; the target trace reported `budget exceeded` at 102.087 ms, packet 0 chars. The ranker label incorrectly defaulted to legacy on timeout. Actual config was contrastive. No claim that Qwen reasoning is fixed until GPU replay passes.

## Change
Warm a scope-to-record index once before requests. The index applies the exact previous entity, table and relationship eligibility rules; request time intersects lexical postings with scope postings. Cache compiled phrase patterns. Source binding, review checks, score, sort, context budget 900 chars and 100 ms deadline stay unchanged. Explicit-table branch retains its old matching behavior. No new inference, answer override or model change. Timeout stays fail-closed and identifies actual ranker.

## CPU results
28/28 TEXT tests, 4/4 Guarded CALC tests (450 mutations, 0 wrong); scope-index equivalence on all 135 entities; 95 development/source-led inputs produce identical checks, evidence IDs and context packets compared with DEV2.1.1. Target local latency 21.722 -> 0.854 ms in a paired programmatic comparison; 10 separate default-budget probes P50 0.9195 ms, max 2.351 ms. Actual GPU host timings will differ. Hypothesis property test skipped locally, required in GPU runner. See docs/evidence/dev212_cpu_report.json.

## Run
Upload AI4Industry_v226_DEV2_1_2_Source.zip to Drive AI4Industry/uploads and open DEV2.1.2 notebook. Existing /content/ai4i-dev211/base cache reused automatically when pinned marker matches. Set REUSE_DEV21=True only if the preceding run used /content/ai4i-guard14/base. Stop prior server first. Full paired 34-case replay plus three target repeats in assist; output separate target_repeats.json. Gold never sent to service. Gate requires 12/12 TEXT, 22/22 regression, 8/8 CALC activations, no regressions, target source injection and three correct source-injected repeats. No release promotion automatically. Default TEXT off, planner off, Guard CALC on. No change to submitted Docker tag.
