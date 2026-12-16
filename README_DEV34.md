# DEV3.4 — Reliability & guarded TEXT/CALC trial

**Not a production release.** Default production `service:app` stays unchanged;
`dev34_service:app` defaults to shadow (baseline answer). The isolated GPU QA
runner explicitly sets `AI4I_DEV34_MODE=trial` to test actual fast responses.
No client may send a candidate, proof, binding or mode. Roll back by restarting
with `service:app` or `AI4I_DEV34_MODE=off`. Within a process, downgrade to
shadow/off only via operator environment; cannot upgrade the initialized gate
from shadow to trial. A caught planner/native-format exception opens a
process-local circuit breaker; the baseline remains in use until restart.

## Scope and policy

- Preserve old CALC, existing guarded solvers and vision fallback. A new proof
  can only preempt baseline for a strictly explicit, nonvisual text layout,
  supported relationship-only route, complete option checks and all evidence
  bound to the runtime source. The conservative visual regex may reject
  valid text; this is deliberate. Exact same raw goes to fallback.
- No DEV3.3 neural/normalized hypothesis route, table/visual-dependent fact
  route or incomplete proof gets trial authorization. This is not a general
  semantic verifier: it rechecks proof structure and provenance but trusts the
  reviewed proposition compiler's semantic interpretation.
- Re-run actual FTReady parser/validator until the model boundary using
  `engine_probe`; independently verify `scoring.parse` and `format_answer`
  contract before serving. If any check fails, fallback. No Qwen call on an
  accepted route. 200 ms proof and 300 ms total *acceptance* budgets; synchronous
  calls are not forcibly interrupted, so this is not a hard latency bound.
- E5/BGE not loaded or called in this runtime. Global retrieval code retained
  for future experiments, not active production assistance. No new weights.
- Existing answer-bearing production manifest untouched. Dedicated shadow
  manifest includes the new gate. QA cases are not copied into runtime.

## Reproduce

`python tools/verify_source.py`

`python tests/dev34/test_dev34.py`

`python tests/dev34/eval34.py --prior /path/to/v226-dev30-shadow-20261215-063653.zip --out /tmp/dev34-report`

The local run uses synthetic source binding and stored HTTP responses, not a
real FTReady parser, model or GPU. The new 16 determinate cases and 12
adversarial cases are same-author source-led development, not independent.
No FreshHoldout60. The GPU runner uses one pinned runtime, 362 proof-only
requests, 12 adversarial audits, and 94 actual HTTP requests; it calls baseline
separately only for cases served by the trial (otherwise fallback already ran
baseline). Stores both responses and timings. No automatic promotion after PASS.

## Release criteria still outstanding

Actual FTReady trial on GPU, paired accuracy/latency and parser verification;
independent development validation before any deployment; final frozen-system
assessment and A30 offline peak-VRAM test. Keep trial narrow or off if errors
appear. Baseline CALC unchanged; no claim of new CALC accuracy. Vision is the
next engineering branch once TEXT/CALC trial is validated.
