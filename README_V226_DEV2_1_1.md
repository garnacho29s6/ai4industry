# DEV2.1.1 — Fix TEXT evidence retrieval (not DEV2.2)

## Root cause confirmed
`dev2-text-12`: control, legacy, contrastive all AD vs ABD. Legacy/contrastive logs had 0 records and 0 packet chars; full runtime binding matched 1630/1630 blocks. KB contains `edge_rule_009`, b00441 PDF p85 (printed p70), but entity anchoring did not map `bit chẵn lẻ một chiều` to `Parity một chiều`. The source also distinguishes exact odd error count from the maximum guaranteed detection count HD−1. No raw generated tokens are available, so model vs postprocessing cause is not conclusively isolated.

## Patch
Only two production files changed: `text_semantic.py`, `text_reasoning.py`. Add whole-phrase entity aliases for single parity and canonical query expansion; retain source verification and no automatic answers. Add the verified paragraph excerpt and concise reading note to the existing contrastive evidence packet. No question IDs/answer labels in runtime, no model weight changes, no extra inference. Legacy rank unchanged. Default TEXT off, Guard CALC on, planner off, vision and baseline unchanged. The new behavior is active only when `AI4I_V226_TEXT_MODE=assist` and `AI4I_V226_TEXT_RANK=contrastive`.

## Local QA
25/25 TEXT tests (9 new), 4/4 CALC test methods including 450 numeric mutations, zero wrong in those fixtures. Simulated bound CPU evidence: old 0 chars → new 865 chars for case 12; other 11 TEXT packets byte-identical. All 44 eligible source-led relations still retrieved, 705 table coordinate fixtures. These are CPU unit/development evidence tests, not GPU accuracy. See docs/evidence/dev211_cpu_report.json. Full native/GPU gates still required; local runtime lacks FTReady weights and several optional QA dependencies.

## GPU QA (Colab)
Upload full `AI4Industry_v226_DEV2_1_1_Source.zip` to Drive `AI4Industry/uploads/`. Open accompanying notebook or extract and run `tools/run_dev211_gpu.py --source <zip> --out <new output dir>`. Fresh pinned base by default; optional `--reuse-dev21` updates the previous local cache at `/content/ai4i-guard14/base` only if its pinned marker matches. Stop old QA first. No Docker daemon or push required. The script runs control and assist on the same GPU session, 12 TEXT + 22 regression each, and requires packet b00441, 12/12, 22/22, 8 native CALC activations and zero regressions before gate_pass. Review latency separately. Chroot QA is not A30 Docker certification. Gold is used by the scorer, never in the HTTP request. On failure logs remain in output folder; use a new output path on rerun. This harness was syntax checked only locally.

## Release
Do not change submitted image/latest. CI candidate tag `v226-dev2.1.1`; default flags still off for TEXT. To test assist on a built candidate, set environment `AI4I_V226_TEXT_MODE: assist`, `AI4I_V226_TEXT_RANK: contrastive` in a separate compose override, restart service and test. No release promotion without actual GPU gate. Historical readmes describe previous candidate only.
