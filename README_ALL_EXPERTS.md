# AI4Industry v226 DEV2.5–2.6 All Experts (QA only)

Base: DEV2.5–2.6 Neural Source, using validated DEV2.2–2.4 guard configuration. Choice Funnel remains OFF. Qwen and the prior mathematical/table/parity guards are unchanged. New planner and expert candidates never replace native answers. No fine-tuning or holdout. Do not publish this QA build as production.

## Run
Upload `AI4Industry_v226_DEV2_5_6_All_Experts_Source.zip` to `MyDrive/AI4Industry/uploads/`. Open the accompanying Drive Lite notebook. The notebook extracts the runner only; all other code stays in the source ZIP. Run on a Colab GPU. Reuse the existing pinned base cache if idle. The runner writes the final results ZIP in `qa_results`; send it back even if a checkpoint is unavailable.

## Model choices and provenance
- mDeBERTa: `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`, fixed revision from DEV2.6, MIT.
- SemViQA-TC: `SemViQA/tc-infoxlm-viwikifc`, MIT; official claim/evidence order and NEI/SUPPORTED/REFUTED mapping. Only the three-class component, not the full two-step pipeline. Official model class loaded from `semviqa==1.1.10` wheel (SHA256 pinned from PyPI); no package-wide installation, no remote code from HF, no upgrade of baseline dependencies. Official model source/weights could not be downloaded in the authoring environment; compatibility must be confirmed by the strict GPU worker.
- Vi-MRC: `SemViQA/vi-mrc-large-viwikifc`, public MIT checkpoint trained for evidence extraction. Replaces the originally proposed gated `nguyenvulebinh/vi-mrc-base`. This is the large/evidence-extraction variant, not the original base reader. Use standard AutoModelForQuestionAnswering only if strict weight loading succeeds. The null margin is a conservative diagnostic heuristic, not a calibrated no-answer probability.
- Models resolve to a fixed commit at first download and store revision and upstream weight digest in the local snapshot manifest. Subsequent runs reuse that pin. Only safetensors, approved tokenizer/config files and model cards; no pickle. The runner audits each checkpoint and all three combined with the existing logical parameter count. Models are loaded sequentially, not simultaneously. Model weights are not in the source ZIP.

Refs: https://huggingface.co/SemViQA/tc-infoxlm-viwikifc ; https://huggingface.co/SemViQA/vi-mrc-large-viwikifc ; https://pypi.org/project/semviqa/1.1.10/ ; https://arxiv.org/abs/2503.00955 .

## QA protocol
1. Verify source, dependencies, native parser/guards and CPU unit tests. One Qwen server runs 54 known developer cases + one parity repeat with guards ON and planner SHADOW. Capture the original native RAG context and source-binding evidence once, only in explicit QA capture mode. No answers/gold are supplied to workers.
2. Stop Qwen, run three separate pretrained GPU workers with the same captured context. Each records candidate, evidence, abstention reason, latency and device peak memory. Errors are recorded separately and do not prevent other workers from running. Skipped guard/vision cases are not considered expert successes. NLI/TC compare identical eligible claims; reader evaluates only eligible single-choice lookup cases and demands a unique exact option match. The reader is not meant for abstract logic.
3. Report each expert's counterfactual result with fallback to the actual baseline, coverage, rescues, regressions, latency and checkpoint counts; no automatic routing promotion. An incomplete worker or no scored cases is not a successful experiment. All-expert aggregate budget is conservative, even though sequential evaluation doesn't need all models resident.

Latency measured with Qwen unloaded is isolated expert latency; it is not production co-resident overhead or end-to-end speedup. The 54 developer cases aren't an independent holdout. A candidate differing from the baseline is not a validated improvement until evaluator gold confirms it. None of the new experts has been run with actual weights in the authoring environment. Hypothesis and full native service require the pinned Colab runtime.
