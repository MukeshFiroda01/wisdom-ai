# NRA gate status adjudication: branch milestones vs frozen acceptance — 2026-12-29

## Executive decision

The repository contains later PR-level claims of bounded G4 and G5 passes, which explain the reported **3/7 milestone scoreboard**. However, after comparing those PRs against the frozen gate definitions and the older cross-gate methodology audit, the available evidence does **not yet establish three fully passed gates under the original complete acceptance protocol**.

Keep two labels separate:
- **3/7 bounded milestone claims:** G3, G4 and G5, as reported in the December 27 PR #65/#66 work and the project's reported scoreboard.
- **1/7 fully established against the original strict protocol in the inspected canonical ledger:** G3 only.

This is not a silent downgrade or a change of threshold. It is a clarification that two later bounded sub-results were called passes in their own PRs, while their own scope notes and the frozen criteria leave required parts untested.

## Frozen criteria recovered from the evidence ledger

The ledger at `research/nra-evidence-refresh-20261223` (blob `bba9dfd2784a780ce80d16ec1bd730e6ea223ffd`) defines:
- G4: at least three independent domains.
- G5: at least 10% end-to-end cost reduction, with 95% CI lower bound >5%.

The same ledger's detailed protocol says G4 requires structurally independent domains, a frozen representation/learning protocol, zero-shot/adaptation evaluation, sample/compute budgets, domain-specific baselines, and no post-hoc domain-specific rules. It says G5 must include matched end-to-end baselines at equal quality/coverage and account for setup/discovery/compile, warmup, inference, updates, storage, maintenance and reuse break-even; measure wall time, CPU, RSS, allocations, storage and energy where available.

## G3 — retained bounded pass

The ledger records 1,000 held-out compositions in the known nine-operator DSL: 300 each at depths 2 and 3, and 200 each at depths 4 and 5, with 100% held-out exact-task accuracy. It explicitly limits the result to the finite known DSL and does not claim unseen primitives, grammar variants, noisy/incomplete traces or independent task generators. This meets the project's bounded G3 claim at its fixed numerical threshold.

## G4 — PR #65 is a meaningful shared-solver result, not yet the complete transfer protocol

Evidence:
- PR #65 head: `05c8bed95c3f2c6ed38fe32670bb8584a1488dc9`.
- Workflow: `52121382119`, both contract and three-domain rerun jobs succeeded.
- Artifact: `17980991231`.
- The static intervention, temporal and dispatch adapters call one shared `fit_linear_with_intercept` implementation.
- 30-seed reruns show positive improvements and positive lower seed-bootstrap bounds in all reported cells.

Important boundary stated in PR #65's own result report: all domains are synthetic and share a linear least-squares estimator; domain-specific feature construction and intervention assignment remain outside the shared solver. The report calls this implementation-level/task-domain transfer and explicitly disclaims real-world, nonlinear and unrelated-paradigm transfer.

Adjudication: preserve the PR's **bounded shared-estimator milestone**. Do not yet describe it as satisfying the full cross-domain NRA transfer gate. The frozen methodology requires the unchanged discovery/reuse mechanism and independent domain protocols, not merely a common OLS solver called by three domain adapters. Independent public/externally defined domain suites, zero-shot/adaptation measurements and domain-specific baselines are not demonstrated by the PR result note.

## G5 — PR #66 is a strong subroutine optimization, not end-to-end NRA efficiency

Evidence:
- PR #66 head: `1115e8e88138996da13ad4c21e1b9bd63e6e77b6`.
- Workflow: `52121846714`, regression and confirmatory jobs succeeded.
- Artifact: `17981486809`.
- 30 seed clusters, depths 2–5, seven timing repeats, randomized order, warmups, cache construction and enumeration inside the timed call.
- Mean wall-time saving 31.56%, seed-cluster 95% CI 31.09%–32.02%; exact candidate sets and operation counters match the reference.

Important boundary stated in PR #66's own result report: upstream primitive discovery, library learning/maintenance, external oracle/network, process startup, task generation and energy are excluded; Python tracemalloc does not measure native allocations or RSS.

Adjudication: preserve the **bounded version-space enumeration subroutine optimization**. It is not evidence of ≥10% end-to-end NRA cost reduction under the frozen G5 definition. The earlier active-query result around 1% is a different method and remains valid for that method; neither result can be substituted for whole-pipeline accounting.

## Timeline explanation

The 1/7 canonical ledger branch is older than and divergent from the PR #65 and #66 work. The PR #65/#66 heads are themselves divergent and unmerged. Their successful workflows prove that their scoped experiments ran; they do not make their changes part of a common integrated release or automatically supersede the frozen cross-gate protocol.

Therefore:
- Do not erase the reported 3/7 bounded milestone history.
- Do not label G4/G5 as full strict-gate passes until their remaining protocol requirements are met.
- Do not downgrade G3.
- Do not change any frozen threshold.
- Do not merge PRs as part of this reconciliation.

## Next work to convert bounded milestones into full passes

1. G4: freeze a single NRA discovery/reuse mechanism, then evaluate it unchanged on three structurally independent, independently defined domains; publish public/independent datasets, zero-shot and adaptation results, equal-budget baselines, and per-domain raw artifacts.
2. G5: instrument the whole pipeline and matched conventional baseline at equal quality/coverage; include discovery, setup, compilation, startup, updates, storage, maintenance, reuse counts 1/10/100/1,000, CPU, RSS and wall time; report paired seed-cluster intervals and energy if measurable.
3. G3: retain existing bounded pass; pursue unseen grammars and independent task generators as extensions, not retroactive requirements unless the project deliberately broadens the gate.

## Provenance

- [PR #65 G4 shared estimator](https://github.com/MukeshFiroda01/wisdom-ai/pull/65)
- [G4 result commit](https://github.com/MukeshFiroda01/wisdom-ai/commit/05c8bed95c3f2c6ed38fe32670bb8584a1488dc9)
- [G4 workflow](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52121382119)
- [PR #66 G5 bounded prefix cache](https://github.com/MukeshFiroda01/wisdom-ai/pull/66)
- [G5 result commit](https://github.com/MukeshFiroda01/wisdom-ai/commit/1115e8e88138996da13ad4c21e1b9bd63e6e77b6)
- [G5 workflow](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52121846714)
- [PR #39 older evidence ledger branch](https://github.com/MukeshFiroda01/wisdom-ai/pull/39)
