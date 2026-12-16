# FINAL RC5.2 — Compositional Reasoning

Adds a deterministic Vietnamese calculation compiler, explicit typed quantities, composable parity/stuffing/CRC transformations and independent checks of supported options. Uses existing Formula Bank and source block binding. No new checkpoint, no learned neural semantic compiler, no new knowledge bank. Unrecognized intent, ambiguous choices, unsupported conditions and missing source binding abstain. Prior TEXT and VISION candidates take precedence. Original fallback is unmodified. All new paths default to shadow; CALC_MODE=off disables the added gate. Trial is for QA only, not an automatic production promotion. UI is unchanged from RC5.1.

Development uses the 21 DEV5 errors as diagnostic evidence; no benchmark ID or gold used in runtime. CPU replay reconstructs an explicit layout from benchmark metadata (not the actual FTReady parser) and uses simulated source binding; exact old raw/gold hashes and saved baseline verified. 8/300 candidates correct, 3 counterfactual rescues; 282/300 vs 279/300. No independent holdout or new live accuracy. Remaining 18 errors, including ambiguous DeviceNet gold, are unchanged in counterfactual. No claim of 30–50% coverage.

Use companion QA pack and notebook for focused actual runtime candidate checks. Preserve original benchmark ZIPs and baseline. Pinned base image is external; full source is not a standalone model-weight package. No Docker/A30 certification yet. No benchmark gold in new runtime modules.

Docker compose deployment as RC5.1, default shadow; do not activate trial in production before evaluation.
