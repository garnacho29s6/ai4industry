# DEV2.9 — Specialized semantic encoder (offline advisory)

DEV2.8.2 production bytes are unchanged. No new code is imported by service.py or included in the production manifest. The previous DEV2.8.2 GPU report (54/54 known regression, 19/19 CPU, 12/12 abstain, 0/3 Qwen semantic selection) is historical, not a new result. No FreshHoldout60, no fine-tuning, no change to Qwen or Vi-MRC. 

## Protocol

- Cached pinned DEV2.8.2 root required, no base pull / Qwen load / server / pip upgrade. Validate actual runtime and manifest, prior report identity, parameter counts, Vi-MRC revision and source binding. All new inference happens in short-lived separate processes; no production files changed. If cache is absent, restore DEV2.8.2 first. Preserve cache and model_cache.
- Frozen 58 source-led probes: 19 CPU direct, 12 prior abstentions, 3 prior Qwen-neural failures, 16 paraphrases of six source-led templates, 8 additional unsupported/ambiguous terms (7 reach ranking). No independent holdout. No benchmark answer labels or quantities passed to encoder. Worker input only id/raw; host scores predictions after worker returns. The source questions include values required for symbolic reasoning but model inputs are property phrases and frozen ontology alias cards only.
- Existing parser/plan generator, explicit conditions, scope, dimensions, source binding, graph routing and three-state proof engine reused. CPU exact-link path untouched; no neural call when grammar rejects. Rank *all* attributes in the entity ontology, including incompatible competitors. A single eligible candidate cannot pass merely by normalization over one candidate. Reject ties, nonfinite scores, missing scopes or source, conflicts and incomplete proof. Consistent interpretation required across options. Even a strong model can confidently link wrong semantics; symbolic proof cannot repair that. This is why all predictions are advisory.
- Lexical Jaccard baseline; BGE cross-encoder logits (not probabilities); E5-small query/passage prefixes, masked mean pooling, L2-normalization and cosine. Fixed exploratory gates: lexical >=.50 margin .20; BGE logit >=0 margin 1.0; E5 cosine >=.80 margin .03. NOT calibrated. Save all raw rankings, score/margin, top-one accuracy, accepted links, wrong answer/attribute, CPU/negative cases and timing. No test-set tuning.
- BGE: BAAI/bge-reranker-v2-m3 revision 995ec6ee29e8a96b27eee66c584c4340104ab8e5 (Apache-2.0), SHA256 d9e3e081faff1eefb84019509b2f5558fd74c1a05a2c7db22f74174fcedb5286; model file ~2.27 GB. E5: intfloat/multilingual-e5-small revision fd1525a9fd15316a2d503bf26ab031a61d056e98 (MIT), SHA256 1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477; ~471 MB. Download only safetensors/config/tokenizer, check upstream LFS hash and license, cache in Drive. Offline, no remote code, no model package installations. FP16 CUDA, models evaluated sequentially, actual stored tensor elements and loaded parameters audited. Include retained Vi-MRC in budget; no assertion about client OCR or concurrent VRAM.
- Quality gate for each encoder: >=2/3 old neural and >=8/16 new paraphrases correct; all 19 CPU and all 20 mandatory abstentions correct; zero wrong answers, wrong attribute links, accepted negative links or worker errors; all 16 new ranked. These are exploratory gates, not production promotion. Exit 0 = completed and at least one encoder passes, 2 = completed and neither passes, 1 = incomplete/runtime failure. Always save diagnostics. 

## Local verification

9 contract tests including 19/19 old CPU, 12/12 old abstentions, 19/19 simulated correct semantic links (3 old +16 new), 19 paired option permutation/polarity checks with identical model inputs, uncertainty, wrong-dimension top candidates, missing source, deadline, nonfinite scores, E5 pooling and false-link quality gate. Lexical actual local: 0/3 old, 2/16 new, 20/20 abstentions, zero wrong candidates. Mock scoring is NOT actual encoder inference. GPU checkpoints unavailable in local environment; the notebook is required to assess real neural quality and measured GPU latency. The prior regression is not rerun because production bytes are identical; no new production regression claim.

## References

- https://huggingface.co/BAAI/bge-reranker-v2-m3/tree/995ec6ee29e8a96b27eee66c584c4340104ab8e5
- https://huggingface.co/intfloat/multilingual-e5-small/tree/fd1525a9fd15316a2d503bf26ab031a61d056e98

## Colab

Upload full source into MyDrive/AI4Industry/uploads. Use Drive Lite notebook. Prior report v226-dev282-linking-20261214-161316.zip should be in qa_results; set PRIOR if renamed. Run cells 1,2,3. No runtime restart/cache deletion. First run downloads ~2.8 GB total; reused pinned snapshots verified. Existing DEV2.8.2 runner remains available if a fresh runtime is needed. 
