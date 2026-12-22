# NRA Independent Reproduction Package

## Purpose

This package is intended to let a researcher outside the authoring group reproduce the current NRA gate evidence. It is a protocol and evidence index, not a claim that independent reproduction has already happened.

Repository: `MukeshFiroda01/wisdom-ai`

The seven-gate question is:

> Can NRA discover useful computational structures from demonstrations and outperform conventional methods on unseen tasks, when discovery and reuse costs are included?

NRA is a research candidate. Results on bounded synthetic workloads do not establish general intelligence or broad superiority.

## Frozen acceptance floors

| Gate | Acceptance floor |
|---|---|
| G1 Primitive discovery | At least 99% exact correctness and at most 1% false discoveries |
| G2 Generalization | At least 95% exact performance on 200 unseen tasks |
| G3 Composition | At least 90% exact performance on 200 unseen compositions at depths 2–5 |
| G4 Cross-domain transfer | At least 3 independent domains |
| G5 Efficiency | At least 10% end-to-end cost reduction, with 95% CI lower bound above 5% |
| G6 Robustness | Retain at least 80% of clean-condition advantage under stress |
| G7 Independent reproduction | Independent reproduction within ±20%; target two independent groups |

Do not change these floors after inspecting results. Report failed, inconclusive, and passed-within-scope outcomes separately.

## Reproduction rules

1. Record the exact repository commit, Python version, OS, NumPy/SciPy versions, CPU model, and BLAS implementation.
2. Use the exact seeds, task counts, train/validation/test sizes, and thresholds recorded by each workflow.
3. Preserve untouched test/validation data. Do not tune alpha, BIC margins, thresholds, or model choices against the confirmatory split.
4. Include discovery, setup, serialization/storage, and reuse costs in efficiency comparisons.
5. Preserve all abstentions and failures in denominators. Report proposal coverage separately from accuracy conditional on a proposal.
6. Report seed-level results. Task-level confidence intervals alone do not account for clustered tasks generated from shared seeds.
7. Retain raw JSON artifacts and SHA-256 hashes. A green CI workflow is not a gate pass.

## Evidence index and present limitations

### G1 — primitive discovery

Primary code:
- `research/nra_event/contextual_sparse_affine.py`
- `research/nra_event/noisy_sparse_affine_discovery.py`
- `research/nra_event/contextual_mean_verification.py`
- `research/nra_event/benchmark_contextual_welch_heavy_tail.py`

Required evidence:
- Exact gate, threshold, supports, and coefficients.
- Discovery proposal and abstention rates.
- Held-out verifier acceptance on independent validation observations.
- Null-family false acceptance and uncertainty.
- Seed-level replication and broad null families.

Known limitation: the current heavy-tail study is synthetic. The observed 5% nominal-alpha false acceptance is above the 1% floor. Stricter alpha sensitivity is exploratory until a locked confirmatory set is run. Ambiguous-global-baseline fallback is diagnostic only and must not be silently substituted for the strict result.

### G2 — unseen-task generalization

External dataset:
- ExeDec, pinned at commit `ef046ce2cc3fcd024e32f5dfe00e69700dac82ed`.
- DeepCoder and RobustFill.
- Six official splits: NONE, LENGTH_GENERALIZATION, COMPOSE_DIFFERENT_CONCEPTS, SWITCH_CONCEPT_ORDER, COMPOSE_NEW_OP, ADD_OP_FUNCTIONALITY.

The dataset provenance/schema audit covers all 24 `test_data` and `llm_data` files. At the pinned ExeDec commit, the restricted DeepCoder interpreter matched all 6,000 `test_data` reference programs (18,000 I/O examples); the RobustFill adapter matched all 6,000 reference programs (24,000 I/O examples). Both reported zero parse errors and zero runtime mismatches. These are adapter compatibility results only; they do not measure NRA synthesis accuracy. G2 still requires an NRA solver and conventional baselines on untouched unseen tasks.

### G3 — composition

Current evidence is limited to the bounded nine-operator DSL, composition depths 2–5, and the tested held-out task set. The observed 100% exact composition result is not evidence of arbitrary open-ended composition. Independent reproduction and external task families remain required.

### G4 — cross-domain transfer

Current causal-intervention results are synthetic and constitute one domain only. A second temporal system-identification domain has been added in draft PR #27 (`research/nra-g4-dynamical-intervention-domain`): a latent disturbance confounds an observed control input, and randomized-control transitions identify a one-step state-transition rule. Its CI is pending; it is not counted as validated domain evidence yet. The two domains share linear estimation but have different task/data-generating semantics. A third independently defined domain and multi-seed held-out confidence intervals remain required.

### G5 — efficiency

The 30-seed active version-space experiment measured approximately 0.585% mean end-to-end wall-time reduction, with a 95% interval approximately [0.164%, 0.972%]. This is below the 10% floor and its lower-bound requirement. Query-count savings must not be substituted for end-to-end cost savings.

### G6 — robustness

Existing evidence includes heavy-tailed/correlated contextual controls, stateful structural-robustness sweeps, and truncated-observation experiments. Short prefixes materially reduce exact state-machine recovery. A qualifying pass must quantify clean-condition advantage and its retention under predeclared stress conditions; robustness is not established by a few successful smoke tests.

### G7 — independent reproduction

No independent external group has yet reproduced the complete result. To qualify, the reproducer should:
- Work from a clean clone at a recorded commit.
- Run the locked protocol without author intervention.
- Publish raw artifacts, environment details, and failures.
- Compare exact metrics and uncertainty with the author-run artifacts.
- Report deviations rather than patching them silently.

## Required final report format

For every gate, publish:
- Exact commit and artifact hashes.
- Dataset provenance, license, split, and preprocessing.
- Task and seed counts.
- Baselines and their configurations.
- Point estimates and uncertainty.
- Abstention/failure counts.
- Discovery/setup/storage/reuse costs where applicable.
- Known limitations and the exact scope of any pass.

A gate is not passed merely because tests pass, a benchmark script runs, or a result is promising.

## G1 source-level audit findings (open)

The previous five-seed heavy-tail artifact is a diagnostic baseline, not confirmatory evidence:

- True-switch tasks: 469/500 proposals; 31 abstentions. All 469 proposals matched the known full mechanism before verification.
- True-switch abstentions: 22 `global_fit_failed`, 9 `ambiguous_threshold`.
- Variance-only null: 20/385 verifier accepts at alpha 0.05 (5.19%).
- Correlated variance-distinct null: 20/394 accepts at alpha 0.05 (5.08%).
- At alpha 0.001: zero observed accepts in either null family (0/385 and 0/394); the task-level Wilson upper bounds were approximately 0.988% and 0.966%. Those intervals do not account for seed clustering.
- At alpha 0.001, 468/469 proposed true-switch candidates passed verification, but only 468/500 requested true-switch tasks were fully recovered (93.6%). Abstentions count as missed discoveries for end-to-end coverage.

Open implementation/statistical questions that must be tested rather than assumed away:

1. **Global support ambiguity:** the strict global sparse-affine fitter abstains when distinct supports are within the BIC ambiguity margin. The contextual search then stops before trying a local regime split. An opt-in diagnostic fallback now retains the deterministic minimum-BIC global support for the baseline only; it must be compared against the strict path on untouched tasks before any default changes.
2. **Threshold near-ties:** every adjacent unique context value is a candidate split. The current ambiguity rule abstains when a different threshold lies within the BIC margin, including nearby thresholds on the same feature. The threshold profile and near-optimal interval should be reported to distinguish feature ambiguity from a narrow threshold plateau.
3. **BIC model accounting:** local regime fits each estimate their own residual scale, while the current split score adds one threshold-parameter penalty. The incremental penalty for an additional regime-specific variance parameter is not explicit. Compare shared-variance and separate-variance likelihood formulations before changing the score.
4. **Heavy-tail misspecification:** support selection uses least squares and Gaussian BIC while the stress generator uses Student-t noise with three degrees of freedom. Robust-loss or Student-t likelihood alternatives need paired comparisons and exact mechanism checks.
5. **Multiplicity and prevalence:** the validation split is independent of training-time feature/threshold search, but only a small set of synthetic null families has been tested. Null acceptance conditional on a proposed candidate is not the deployment false-discovery proportion, which also depends on the true/null prevalence mixture. A paired BIC sensitivity experiment now tests the incremental penalty for a second regime-specific residual variance; it is exploratory and leaves the default score unchanged.
6. **Coverage denominator:** report exact recovery among all requested tasks, among proposed candidates, and among verifier-accepted candidates separately. Never let abstentions disappear from the end-to-end denominator.

No threshold or acceptance floor is changed by these findings.


## G1 latest 30-seed heavy-tail verifier audit

Run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51014102576  
Commit: `bf59c318df021463f1e3c2d1b5c3b5cd97576f19`  
Execution: 30/30 per-seed jobs succeeded; 30 raw seed artifacts were uploaded. Seeds: 20261231 and 20270101–20270129. Each seed contains 20 tasks per family; train size 500; validation size 2,000; standardized Student-t noise (df=3); correlated context features with correlation 0.85; predeclared alpha 0.05.

| Family | Requested | Proposed/tested | Verifier accepts | Rate among proposals |
|---|---:|---:|---:|---:|
| True contextual switch | 600 | 551 | 551 | 100% accepted conditional on proposal |
| Variance-only null | 600 | 462 | 18 | 3.90% |
| Correlated variance-distinct null | 600 | 462 | 20 | 4.33% |
| Combined nulls | 1,200 | 924 | 38 | 4.11% |

The true-switch discovery pipeline abstained on 49/600 tasks (8.17%). Full-mechanism recovery after verification was 551/600 = 91.83%; seed-cluster bootstrap 95% interval for mean per-seed recovery was 89.17%–94.33%. Conditional verifier acceptance of proposed true-switch candidates was 551/551, but this must not be confused with end-to-end recovery.

For combined nulls, the pooled false acceptance was 38/924 = 4.11%. Seed-cluster bootstrap 95% interval for mean per-seed false acceptance was 2.82%–5.62%. Separate seed-bootstrap intervals were 2.46%–6.14% for variance-only and 2.73%–5.78% for correlated variance-distinct nulls. These intervals are based on 30 seed-level rates; pooled Wilson intervals answer a different question and should not be substituted for the cluster bootstrap.

**Interpretation: G1 remains failed.** The false-acceptance rate exceeds the 1% floor, and full-mechanism recovery is below the 99% floor. The run's successful CI completion validates execution and artifact generation, not the scientific acceptance criteria.

## G1 alternative-null audit execution status

Run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51014092962  
Commit: `62abca1684dc055523ba2f6c9f009b6a1d45aad9`

Regression tests and the one-task workload profile succeeded, but all 30 seed shards were ultimately cancelled. There are no complete alternative-null aggregate results from this run. Do not count it as a completed audit or silently combine partial output with the heavy-tail run.

## G4 additional domain work

Draft PR #27: https://github.com/MukeshFiroda01/wisdom-ai/pull/27  
The added temporal transition benchmark is pending CI validation. It is not merged and is not a G4 pass. If CI passes, it supplies a second synthetic domain design; the third domain and multi-seed confirmatory evidence are still outstanding.
