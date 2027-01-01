# G1 workload profile and Actions queue audit — 2027-01-01

## Evidence source

- Workflow run: `53094956482` — NRA G1 alternative-null and selection-bias audit.
- Profile artifact ID: `18389322782`, artifact name `nra-g1-workload-profile`.
- Artifact ZIP SHA-256: `da68986d2a713e7cdd83efc38506a5a29c1aa30b62b56855cd9c56a8f547a00`.
- Extracted JSON SHA-256: `5265df52aa50a09c394e81c89c3cba5fe07c052f127e3a8325ab8172bbb3a0a6`.
- Profile run head: `d5a8493bba4bd5cabcf368b0a27d678b86371e3f`.
- Current G1 PR head at this report: `8cf493cccc17feeb959f03f3eda9c59d8a705b80`.
- A GitHub commit comparison confirms the workload implementation and the two sparse-affine discovery files used by this profile were unchanged between those commits. The profile is therefore relevant to the current search implementation, but it is still one synthetic task.

## Measured workload

The workflow's regression-tests and workload-profile jobs completed successfully on the profile run. The profile used:

- Family: `true_switch`
- Seed: `20261231`
- Training rows: 500
- Input dimensions: 12
- Maximum support size: 2
- Minimum BIC improvement: 6.0
- Python: 3.11.18
- NumPy: 2.4.6

Observed:
- 816,544 calls to the existing support-fit routine.
- Support size 0: 10,336 fits (1.27%).
- Support size 1: 124,032 fits (15.19%).
- Support size 2: 682,176 fits (83.54%).
- 478 distinct region row counts.
- Wall time: 18.666 seconds.
- Candidate found; diagnostic outcome `accepted`.

The fit-count proportions are exact for this artifact. Fit attempts are not FLOPs, CPU time, peak RSS, energy or cloud cost. The 18.666-second result is hardware/BLAS dependent.

## Scale implication — planning estimate only

The frozen alternative-null workflow declares 30 seeds × 7 families = 210 family/seed shards, with 20 tasks per shard: 4,200 tasks total. If every task cost the same as this single true-switch profile, the simple projection would be about 78,397 seconds (21.8 hours) serial, or 2.18 hours at ten perfectly utilized workers, before setup, aggregation, queueing and family differences.

This is not a runtime prediction: other families/tasks may be cheaper or more expensive, and the profile is one task only. It is sufficient to show why search cost needs attention before scaling the full sweep.

## Algorithmic bottleneck and safe optimization hypothesis

The current contextual search enumerates all feature supports up to size two for each global/region fit and repeatedly calls `numpy.linalg.lstsq`. At 12 dimensions that is 1 + 12 + 66 = 79 candidate supports per output per region fit. The observed 816,544 calls therefore correspond to 10,336 complete support-enumeration passes.

Potential optimization to investigate on a separate experimental branch:
1. Reuse region-level sufficient statistics (Gram matrix, cross-products and target norm) across support subsets.
2. Solve the resulting tiny intercept-plus-one/two-feature systems in batches where numerically safe.
3. Keep a QR/SVD or `numpy.linalg.lstsq` fallback for rank-deficient, ill-conditioned and cancellation-sensitive cases.
4. Differential-test selected support, coefficients, residual RMS, BIC, ambiguity and abstention against the existing implementation across correlated predictors, duplicate columns, near-collinearity, tiny residuals, heteroskedasticity, heavy tails and extreme finite values.
5. Compare exact candidate recovery and false acceptance before measuring speed. No fast path should change selection or abstention silently.

This is a hypothesis, not an implemented optimization or a scientific result. Do not replace the current implementation until differential correctness and numerical stability are demonstrated.

## Actions queue diagnosis

The same G1 workflow run had:
- `regression-tests`: success.
- `workload-profile`: success.
- The 210 `alternative-null-shards`: queued at last inspection; aggregation could not start until they complete.

The latest G1 workflow and related research runs were repeatedly triggered by commits to the same PR. The G1 alternative-null and heavy-tail workflows lacked a workflow-level concurrency group; exact-mechanism and global-abstention workflows already had one. Added `cancel-in-progress` concurrency groups to the two missing G1 workflows. The shared `tests.yml` already had a per-ref concurrency group. This is queue hygiene only; it does not make any benchmark pass and does not cancel historical runs that predate the concurrency configuration.

The broad `nra-research.yml` pull-request workflow also runs a large sequential research/benchmark job on changes under `research/nra_event/**`. A run on another research branch had completed 27 of 56 steps and was in progress during this audit. It was deliberately not interrupted. Consider separating quick regression tests from opt-in expensive benchmark suites after that run completes.

## Current evidence boundary

- One G1 workload profile exists; no 210-shard aggregate is available from the latest-head run.
- The profile does not validate the null calibration, false-discovery rate, exact primitive correctness or G1 acceptance threshold.
- No gate threshold changed.
- No PR merged.
