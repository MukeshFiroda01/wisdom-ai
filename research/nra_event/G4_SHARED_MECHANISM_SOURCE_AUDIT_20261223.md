# G4 source audit — shared NRA mechanism is not yet demonstrated

Inspection date: 2026-12-23  
Relevant open PRs: #27 (temporal intervention), #31 (dispatch policy), #45/#50 (FSM and equal-supervision control).

## Finding

The current three-domain evidence consists of three domain-specific procedures, not one shared NRA discovery-and-reuse mechanism:

| Domain | Current procedure | Representation / learner | Evaluation |
|---|---|---|---|
| Finite-state composition | Learn component Mealy machines, then product-state compose | Prefix-tree + RPNI-style state merging; separate EDSM-inspired comparator | Exact held-out event/output sequences |
| Temporal system identification | Fit a one-step transition equation from randomized-control samples | NumPy least-squares / OLS | Interventional next-state RMSE |
| Dispatch-policy learning | Fit separate per-server linear cost curves, then choose lower predicted cost | Per-arm OLS; no discovered reusable primitive is transferred | Held-out policy regret and oracle agreement |

The code inspection confirms that the dynamical system learner calls `np.linalg.lstsq` on a fixed two-feature design, while the dispatch learner separately fits two arm-specific linear models. The FSM learner uses Mealy state merging and an explicit product-state composition operator. These are not the same algorithm, learned object, or reuse interface.

## Consequence

The experiments are useful evidence that different standard methods can exploit interventions or compositional structure in separate synthetic tasks. They do **not** establish that NRA discovers one useful computational structure from demonstrations and transfers/reuses it unchanged across independent domains. Three benchmark domains alone do not satisfy the intended G4 scientific claim if each uses a different task-specific algorithm.

G4 remains open. Do not upgrade it based solely on the number of domains.

## Required common-mechanism experiment

Before a G4 pass can be considered, define and freeze one domain-neutral primitive interface and one discovery/reuse procedure. Then run that unchanged implementation in all three domains:

1. **Common input contract:** demonstrations are supplied as input/output episodes or transitions. Domain adapters may encode observations, but must not perform the discovery, choose the primitive family, or inject hidden labels.
2. **Common learned object:** the output is a serializable primitive with explicit preconditions, state/update semantics, output semantics, and a defined behavior for unsupported inputs.
3. **Common reuse path:** held-out tasks are solved by composing/reusing the discovered object through the same generic executor. Domain-specific code may only adapt raw observations to the common contract and decode predictions.
4. **Matched supervision:** direct baselines and the common method receive the same information, including intermediate labels where available. Count labels/information, not just rows or bytes.
5. **Held-out evaluation:** independent generators/seeds and tasks; no training task or test trajectory reused for tuning. Keep the existing per-domain metrics and add exact failure/abstention counts.
6. **Full cost accounting:** include adapter, discovery, serialization, storage, composition, and execution costs. Report setup and amortized reuse separately.
7. **Ablations:** compare common primitive reuse against (a) domain-specific conventional baseline, (b) no-reuse direct learner, and (c) shuffled or incompatible primitive library.
8. **Transfer test:** discover on one subset of domains and reuse without changing the discovery algorithm on another domain. Domain adapters may be written in advance, but no domain-specific learner or post-hoc primitive rewriting is allowed.

## Acceptance discipline

- Preserve the frozen G4 floor: at least three independent domains.
- A count of three domains is necessary, not sufficient; the shared mechanism must be unchanged across them.
- Publish the exact source commit, raw artifacts, per-seed metrics, confidence intervals, failures, supervision accounting, and total cost.
- No gate status changes until the complete cross-domain protocol and independent verification are reviewed.

This document is a source-level limitation audit and experimental requirement, not a new benchmark result or a change to any frozen threshold.
