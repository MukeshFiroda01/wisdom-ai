# NRA gate timeline reconciliation — 2026-12-29

## Purpose

This note reconciles the stale `1/7` header in the evidence-refresh ledger with later gate-specific evidence that was developed on separate, unmerged research branches. It records provenance; it does not alter frozen thresholds, broaden any gate's scope, or claim that all work is integrated on one branch.

## Reconciled bounded scoreboard

**Latest evidence-backed bounded scoreboard: 3/7 — G3, G4 and G5.**

| Gate | Bounded decision | Evidence anchor | Scope boundary |
|---|---|---|---|
| G3 | Passed | Existing nine-operator known-DSL composition evidence recorded in the ledger and referenced by the methodology audit | Finite known DSL; does not establish unseen primitive families or global semantic equivalence from finite probes |
| G4 | Passed | PR #65, head commit `05c8bed95c3f2c6ed38fe32670bb8584a1488dc9`; workflow `52121382119`; artifact `17980991231` | Three independently specified synthetic intervention domains using one unchanged shared OLS estimator implementation; not real-world or nonlinear transfer |
| G5 | Passed | PR #66, head commit `1115e8e88138996da13ad4c21e1b9bd63e6e77b6`; workflow `52121846714`; artifact `17981486809` | Bounded version-space enumeration subroutine, 64-entry prefix cache, equal-weight depth mix; not whole-pipeline NRA efficiency |

## G4 evidence details

PR #65 documents one shared function, `research.nra_event.g4_shared_estimator.fit_linear_with_intercept`, called by the static intervention, temporal system-identification and dispatch-policy adapters. The contract test verifies that all adapters use that exact solver.

The 30-seed reruns reported:
- Static intervention: 12/12 declared cells positive; relative RMSE reductions 38.76%–77.84%, with positive lower 95% seed-bootstrap bounds.
- Temporal dynamics: 3/3 cells positive; reductions 43.49%–43.64%, with positive lower bounds.
- Dispatch policy: 3/3 cells positive; regret reductions 90.56%–99.45%, with positive lower bounds; 30/30 positive seeds in each condition.

Workflow `52121382119` completed both `contract-tests` and `three-domain-confirmatory-rerun` successfully. Artifact ZIP SHA-256 recorded in the result note: `b4b03aede019098d5de78e7d5cfafbcb0bf85db3804395656a1abe9ad74aba75`.

The accepted scope is three synthetic intervention domains sharing the same linear least-squares estimator. It does not support a claim of real-world transfer, general causal discovery, or transfer to unrelated/nonlinear learning paradigms.

## G5 evidence details

PR #66 predeclared a 64-entry bounded prefix cache and compared it with no prefix cache across 30 independent seed clusters and depths 2–5. Both methods were warmed; seven timing repeats were taken per policy/task; execution order was randomized; cache construction and version-space enumeration were inside the timed call; exact candidate sets and operation counters had to match the reference enumerator.

The equal-weight depth-mix mean wall-time saving was **31.56%**, with seed-cluster bootstrap 95% CI **31.09%–32.02%**. Exact candidate/counter equivalence held for every row. The confirmatory and regression jobs in workflow `52121846714` both succeeded. Artifact ZIP SHA-256 recorded in the result note: `84e825a9c0bd4e9a9d5204be7b53280b9860dbab69cac0a38a57382b4728ab3c`.

Scope is explicitly limited to this bounded version-space enumeration workload and its declared depth mix. Upstream discovery, library learning/maintenance, external oracle/network, process startup, task generation, energy and full pipeline cost are outside the measurement.

## Why the ledger said 1/7

The evidence-refresh ledger branch (`research/nra-evidence-refresh-20261223`, PR #39 head `41566afdf34309547f23a6721f93def49df48d4e`) retained the earlier 1/7 snapshot. PR #39 is based on `research/nra-independent-reproduction-kit` and does not contain the G4/G5 evidence commits.

The G4 and G5 results were developed independently:
- PR #65: base `research/nra-g4-intervention-policy-domain` at `fae760c659d31897fa851b6b7a56c4a0c825e741`; head `research/nra-g4-shared-estimator-core-20261227` at `05c8bed95c3f2c6ed38fe32670bb8584a1488dc9`.
- PR #66: base `research/nra-g5-memory-limitations-fix` at `341f5b8ff6b85111fc54a8a0dcf7a64fead1b707`; head `research/nra-g5-bounded-prefix-confirmatory-20261227` at `1115e8e88138996da13ad4c21e1b9bd63e6e77b6`.

GitHub compare results show the ledger head, G4 head and G5 head are divergent histories, not one linear sequence. The ledger's 1/7 is therefore a stale branch-local snapshot, not a complete inventory of later independent gate evidence. The two gate PRs remain open, draft and unmerged; their evidence is still inspectable on their exact commits and workflows.

## Do not conflate the G5 experiments

The earlier active-query-versus-fixed-order study (PR #59 and related diagnostics) measured a different selector and reported roughly 1% wall-time savings. That negative result remains valid for that method. It does not overwrite the distinct bounded prefix-cache experiment in PR #66, which includes cache construction and exact enumeration in its timed call and meets the frozen G5 floor for its declared workload.

Neither result establishes that the entire NRA pipeline is cheaper.

## Remaining gates

G1, G2, G6 and G7 remain unpassed on the evidence reviewed for this reconciliation. This note does not upgrade them. It also does not merge PRs or modify any acceptance threshold.

## Provenance links

- [PR #39 — stale evidence-refresh ledger branch](https://github.com/MukeshFiroda01/wisdom-ai/pull/39)
- [PR #65 — G4 shared estimator across three domains](https://github.com/MukeshFiroda01/wisdom-ai/pull/65)
- [G4 result commit](https://github.com/MukeshFiroda01/wisdom-ai/commit/05c8bed95c3f2c6ed38fe32670bb8584a1488dc9)
- [G4 workflow](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52121382119)
- [PR #66 — G5 bounded prefix-cache confirmatory result](https://github.com/MukeshFiroda01/wisdom-ai/pull/66)
- [G5 result commit](https://github.com/MukeshFiroda01/wisdom-ai/commit/1115e8e88138996da13ad4c21e1b9bd63e6e77b6)
- [G5 workflow](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52121846714)
