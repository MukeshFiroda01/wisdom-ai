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


## Evidence addendum — 2026-12-23

### G1 exact mechanism recovery audit (execution pending)

Draft PR #29: https://github.com/MukeshFiroda01/wisdom-ai/pull/29

A separate 30-seed audit now compares the discovered context feature, threshold, both regional supports, intercepts, and coefficients against the known generator. The frozen audit uses exact context-feature/support matching, threshold absolute error ≤0.10, and coefficient absolute error ≤0.15. Abstentions count as failures in the all-requested-task denominator. PR regression tests passed, but the 30-seed push workflow has not completed. No new G1 recovery rate is available yet. These tolerances are benchmark-specific and must not be presented as universal equivalence criteria.

### G2 204-composition unseen-task audit (first 10-seed result)

Draft PR #30: https://github.com/MukeshFiroda01/wisdom-ai/pull/30  
Run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51220000110  
Commit: `d1234ae16e9f0927a0ff703284fcc69739139275`  
Artifact: `nra-g2-204-unique-unseen-compositions` (SHA-256 `ee4c153d6274901da593e269d744f4ca093c652de7425a6995ca6a70c30c1436`).

The audit uses 204 distinct held-out three-operator programs per seed, 102 separate training programs per seed, six demonstrations per program, and eight held-out I/O examples. It compares conventional breadth-first synthesis to depth three with learned shared-motif synthesis to depth two, using the supplied nine-operator DSL. The artifact contains 10 independent seeds (2,040 task-seed evaluations), not 30:

| Method | Exact held-out rate | Seed-bootstrap 95% CI |
|---|---:|---:|
| Conventional BFS | 97.745% | 97.157%–98.382% |
| Shared learned library | 86.765% | 86.275%–87.255% |

The paired seed-bootstrap interval for shared-library minus BFS is −11.765 to −10.196 percentage points. No seed's shared-library exact rate reached 95%. The shared library learned a median of 19 motifs, yet reduced held-out generalization and increased mean search nodes. The failure is primarily coverage/search failure rather than wrong execution among solved tasks: mean solved coverage was 181.5/204 (88.97%) for the library versus 204/204 for BFS; exactness conditional on a solved candidate was 97.53% for the library and 97.75% for BFS. Mean search nodes were 221.24 for the library versus 161.35 for BFS (+37.0%). This points to insufficient candidate coverage and higher search cost as the immediate failure modes. A post-hoc structural inspection of the raw learned-library definitions, recursively expanded into base operators, found a mean 10.5/34 true two-operator motifs recovered per seed (30.88% recall; range 9–12), with mean precision 71.45% (range 60%–80%) among learned definitions that expanded to exactly two base operators. This diagnostic was computed from the saved artifacts and was not part of the original acceptance metric; it supports incomplete/noisy motif induction as a plausible cause, but does not establish causality. **This G2 method fails the frozen 95% floor.** The workflow was then expanded to 30 seeds for a stronger confirmatory estimate; that expanded run is pending. This bounded DSL experiment does not test unknown primitive invention.

### G4 third-domain dispatch policy audit (pending corrected CI)

Draft PR #31: https://github.com/MukeshFiroda01/wisdom-ai/pull/31

A third task family has been added: dispatching jobs to one of two service systems when historical assignment depends on latent job difficulty, followed by randomized server assignment. It evaluates held-out expected policy regret rather than transition RMSE and uses a sample-matched observational baseline. The first CI exposed a return-value mismatch in the intervention sampler; the sampler was corrected to return latent difficulty for randomization diagnostics. The corrected CI and 30-seed result are still pending. Do not count this as a validated third domain yet.

### G4 corrected temporal-domain result

Draft PR #27: https://github.com/MukeshFiroda01/wisdom-ai/pull/27  
The corrected 30-seed sample-matched system-identification experiment completed. At intervention sizes 250, 1,000, and 4,000, mean held-out interventional RMSE reductions versus same-size observational-only OLS were 43.485%, 43.609%, and 43.645%, respectively. Seed-bootstrap 95% intervals were 43.117%–43.853%, 43.246%–43.954%, and 43.289%–43.978%; all 30 seeds improved at each size. This is a synthetic linear temporal system-identification result. It supports intervention value in that setup, not general causal discovery or NRA-wide transfer. The third domain remains unvalidated.

### G5 peak-memory measurement (pending)

Draft PR #32: https://github.com/MukeshFiroda01/wisdom-ai/pull/32

An opt-in `tracemalloc` profile has been added to the version-space benchmark, with per-policy/task peak Python heap and seed-bootstrap intervals. It excludes native NumPy allocations and OS-level RSS, so it is not total process memory. Existing end-to-end timing evidence remains below the frozen G5 floor; this instrumentation does not change that result.

### G6 corrupted-demonstration audit (pending)

Draft PR #33: https://github.com/MukeshFiroda01/wisdom-ai/pull/33

A 30-seed, 20-task-per-seed stress audit tests deterministic Mealy learners at 0%, 1%, 5%, and 10% output-symbol corruption. It separates end-to-end exact accuracy, proposal coverage, wrong accepted models, and accuracy conditional on proposal, with seed-cluster bootstrap intervals. The deterministic learners are not assumed to be noise tolerant. CI and the raw multi-seed artifact are pending; this is not a G6 pass.

### G2 expanded-seed run

The G2 workflow seed list has been expanded from 10 to 30 independent seeds while retaining the same 204 held-out programs, 102 training programs, six demonstrations, eight held-out examples, and 95% acceptance floor. The expanded run has not yet completed. Do not replace the 10-seed artifact with an assumed 30-seed result.


## Evidence refresh — 2026-12-23 (verified artifacts)

### G1 exact mechanism recovery — completed 30-seed aggregate

Run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51218372727  
Draft audit: https://github.com/MukeshFiroda01/wisdom-ai/pull/29  
Aggregate artifact: `nra-g1-exact-mechanism-aggregate` (SHA-256 `55eacd5007fdd83d008ca221c3efc81e94e9937774b64eb80d5bc77800884ddb`)

All 30 seed shards and the strict aggregate job completed successfully: 600 requested true-switch tasks. Full-mechanism recovery was 521/600 = 86.83%; seed-cluster bootstrap 95% interval was 85.33%–88.33%. All 521 proposed candidates matched every measured component (context feature, threshold, both regional supports and coefficients). The remaining 79 tasks abstained: 58 global-fit failures and 21 ambiguous-threshold cases. The frozen coefficient absolute tolerance in this completed run was 0.10, matching the strict aggregator; threshold tolerance was 0.10. An earlier inspection mistakenly used a stale artifact from a previous experiment with a 0.15 coefficient tolerance; the completed run and aggregate are internally consistent, so no validator correction is needed. The separate PR #35 was closed without merging.

The G1 gate remains failed: exact full-mechanism recovery is below the 99% floor, and the separate 30-seed null audit found 4.11% combined null false acceptance, above the 1% floor. The 100% component match among proposed candidates does not erase abstentions from the all-requested-task denominator.

### G2 expanded 30-seed unseen-composition audit — complete

Run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51224811443  
Draft PR: https://github.com/MukeshFiroda01/wisdom-ai/pull/30  
Artifact SHA-256: `17f376a4489b465feac7087fc0b46db268a6a1392e117b3515df0046401bc309`

Protocol: 30 independent seeds; 204 distinct held-out depth-three programs per seed (6,120 task-seed evaluations); 102 training programs per seed; six training demonstrations and eight held-out I/O examples; supplied nine-operator DSL. Conventional breadth-first synthesis searches to depth three; the shared-library method learns motifs from demonstrations and searches to depth two.

| Method | Mean exact held-out rate | Seed-bootstrap 95% CI |
|---|---:|---:|
| Conventional BFS | 98.06% | 97.70%–98.40% |
| Shared learned library | 86.68% | 86.24%–87.08% |

The paired seed-bootstrap interval for shared-library minus BFS is −11.80 to −10.96 percentage points. Zero of 30 seeds reached the 95% library acceptance floor. This is a clear G2 failure for the current shared-library method, despite the conventional BFS baseline exceeding 95%.

A separate ten-seed demonstration-count sensitivity compared 6, 12 and 24 examples per training task. Library exact rates were 86.76%, 86.47% and 86.76%; exact recovery of the generating two-operator motif bodies was 30.88%, 32.35% and 32.35%. More examples did not materially repair the library. A follow-up audit now measures whether the true program/motif is present in the exact-fit candidate set and whether the selection procedure chooses it; that diagnostic is still running. Do not interpret exact direct-motif recall as a complete measure of hierarchical macro equivalence.

### G4 third task-domain dispatch-policy audit — complete, scope-limited

Run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51225067950  
Draft PR: https://github.com/MukeshFiroda01/wisdom-ai/pull/31  
Artifact SHA-256: `42d6aa5f838d2b1d890b86bcc569ededd77fb3867ab042d4b0f29217c5020d86`

This synthetic task family assigns jobs to one of two service systems. Historical assignment depends on latent job difficulty, while intervention assignment is randomized. The learner sees job size and assigned-server cost, not latent difficulty; it estimates per-server expected cost curves and chooses a dispatch policy. The primary metric is held-out expected policy regret against a same-size observational-only baseline.

| Randomized intervention assignments per seed | Mean regret reduction | Seed-bootstrap 95% CI | Seeds improved |
|---:|---:|---:|---:|
| 250 | 92.12% | 86.75%–96.58% | 30/30 |
| 1,000 | 98.58% | 97.93%–99.14% | 30/30 |
| 4,000 | 99.58% | 99.39%–99.74% | 30/30 |

This is a positive third application-domain result, but it remains synthetic and uses per-arm linear least squares, as do the other intervention studies. It should not be treated as proof of a third independent learning mechanism or broad NRA transfer. G4 remains open pending an explicit independence review and stronger evidence that the same discovered structure transfers across genuinely distinct domains.

### G5 peak Python heap and end-to-end cost — complete

Run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51219382108  
Draft PR: https://github.com/MukeshFiroda01/wisdom-ai/pull/32  
Artifact SHA-256: `2fb5afed0c9400896bd51d0b8387381013acb79d4d6c9f67dcfce23a66e0aa9e`

The 30-seed, 3,000-task paired active-versus-fixed audit reports:
- End-to-end wall-time saving: 1.00%; seed-bootstrap 95% CI 0.72%–1.30%.
- CPU-time saving: 0.99%; CI 0.71%–1.29%.
- Oracle-query saving: 14.61%; CI 12.61%–16.68%.
- Program-evaluation saving: 1.51%; CI 1.19%–1.87%.
- Held-out exact-task-rate difference: 0.00 percentage points.

The optional Python heap profile measured 31,192 bytes mean peak per task for active versus 31,096 bytes for fixed. The paired relative heap difference was approximately −0.31% (active slightly higher), with a seed-bootstrap 95% interval of −0.89% to +0.33%. `tracemalloc` excludes native NumPy allocations and OS-level RSS. The timing improvement remains far below the frozen 10% point-estimate and 5% lower-confidence-bound requirements. **G5 fails.**

### G6 corrupted-demonstration robustness — complete; fails the retention floor

Run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51225145802  
Draft PR: https://github.com/MukeshFiroda01/wisdom-ai/pull/33  
Artifact SHA-256: `984fa819960f238c9cd1d349c1f15598b2f4bba4ade1d3478e9a7ec62490e383`

Protocol: 30 seeds, 20 four-state binary-output Mealy tasks per seed, 16 training episodes of length eight, 100 held-out sequences per task, and independent Bernoulli output-symbol corruption at 0%, 1%, 5% and 10%.

| Learner | Clean exact rate | 1% corruption | 5% corruption | 10% corruption |
|---|---:|---:|---:|---:|
| Prefix tree | 5.90% | 2.88% | 0.19% | 0.00% |
| State merging | 95.81% | 44.73% | 2.37% | 0.00% |
| EDSM Mealy | 98.37% | 45.74% | 2.50% | 0.00% |

EDSM retained only 46.32% of its clean advantage over the prefix-tree baseline at 1% corruption, 2.49% at 5%, and 0% at 10%. State merging retained 46.44%, 2.44%, and 0%, respectively. The frozen requirement is at least 80% retention under stress. **G6 fails.** The prefix-tree comparator is a weak baseline; retention is reported because it is the predeclared metric, not because that baseline is a strong modern learner.

The G6 artifact, like the initial G4 artifact, had a literal backslash-n appended after the JSON document. Draft PR #38 and PR #37 correct only the artifact terminators; they do not change experiment results.

### Gate status after these runs

- G1: failed; exact-recovery audit still finishing its final seed and aggregate validation.
- G2: failed; shared-library generalization is materially below BFS.
- G3: passed only within its bounded nine-operator, depth-2–5 test scope.
- G4: promising three synthetic task domains, but independent-domain status remains unresolved.
- G5: failed; approximately 1% end-to-end wall-time reduction.
- G6: failed; advantage retention falls below 80% under even 1% corruption.
- G7: no independent external reproduction yet.

A passing CI workflow means the experiment executed and its tests passed. It does not change these scientific gate assessments.


### G2 candidate-selection diagnosis — completed

Draft PR #36: https://github.com/MukeshFiroda01/wisdom-ai/pull/36  
Run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51240034452  
Artifact SHA-256: `f39ae72375a0787a6e0e9fe7c6a6f099da187022022efad271151601b891ff26`

Across ten seeds and 6/12/24 demonstrations per training task, the exact generating three-operator program was present in 100% of the exact-fit candidate sets, and the true two-operator motif prefix was present in at least one candidate for 100% of training tasks. However, the phrase-ranked selector chose a candidate with the true motif prefix in only 25.39%–25.49% of training tasks, and selected the exact generating program in only 24.31%–24.51%. This remained essentially unchanged as demonstrations increased.

Mean exact-fit candidate counts were 7.76, 7.53 and 7.47 per training task at 6, 12 and 24 demonstrations, respectively. This evidence localizes the current failure to candidate selection/library construction rather than missing the correct program in the enumerated candidate sets. It does not prove that every candidate is semantically identifiable on all possible inputs; it shows that the exact generating candidate is present under this benchmark's demonstrations.

Draft PR #40 adds an exploratory comparison of phrase-greedy selection against the existing global compression-cost coordinate-descent selector on the same candidate sets. Its five-seed exploratory run is now complete; the detailed results and limitations are recorded below. The frozen G2 primary result remains failed unless a future predeclared method clears the original 95% floor against the conventional baseline.


### G2 global selector ablation — completed exploratory result

Draft PR #40: https://github.com/MukeshFiroda01/wisdom-ai/pull/40  
Run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51313017703  
Artifact: `nra-g2-global-selection-ablation` (artifact ID `17653882660`; downloaded and inspected)

The five-seed exploratory ablation compared conventional BFS, phrase-support greedy selection, and global compression-cost coordinate descent over the same exact-fit candidate sets. It retained 102 training programs, 204 held-out programs per seed, six demonstrations, eight held-out I/O examples, the supplied nine-operator DSL, and two global-selector sweeps. This is not the frozen 30-seed G2 primary audit.

| Method | Mean exact held-out rate | Seed-bootstrap 95% CI |
|---|---:|---:|
| Conventional BFS | 97.75% | 96.86%–98.63% |
| Phrase selector | 86.86% | 86.18%–87.55% |
| Global selector, budget 8 | 72.35% | 71.47%–73.24% |
| Global selector, budget 16 | 84.90% | 83.53%–86.08% |
| Global selector, budget 34 | 84.90% | 83.53%–86.08% |

The exact generating program and true motif were present in 100% of candidate sets. The global selector chose a true-motif candidate in 21.57% of tasks at budget 8 and 21.96% at budgets 16 and 34; exact-program selection was 20.59%, 20.78%, and 20.78%, respectively. Raising the budget from 16 to 34 did not change held-out accuracy or mean library size (14.2). Global selection plus library construction took approximately 2.20 seconds at budget 8 and 3.68–3.73 seconds at budgets 16/34; phrase discovery took approximately 116.7 ms. Search-node counts were lower than phrase selection at budget 8 but higher at budgets 16/34; this does not establish end-to-end efficiency because global selection overhead is substantial.

Interpretation: this selector did not repair G2. It further supports the diagnosis that selecting useful reusable structure from an available candidate set is the bottleneck. No gate threshold or frozen primary benchmark setting changed. G2 remains failed; conventional BFS remains materially more accurate in this experiment.


### G1 heavy-tail verifier audit — full 30-seed shard review

Run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51014102576  
All 30 seed artifacts were downloaded and aggregated independently (20 tasks per family per seed; 600 tasks per family). This is a three-family heavy-tail/correlated-context stress study, not the seven-family G1 primary null audit.

| Family | Proposed | Abstained | Independent verifier accepts | Accepts / tested |
|---|---:|---:|---:|---:|
| True contextual switch | 551/600 | 49 | 551 | 100% |
| Variance-only null | 462/600 | 138 | 18 | 3.90% |
| Correlated variance-only null | 462/600 | 138 | 20 | 4.33% |

For true-switch tasks, strict recovery was 551/600 = 91.83% (seed-bootstrap 95% CI 89.17%–94.33%). The 49 abstentions comprised 33 global-fit failures and 16 ambiguous-threshold cases. A diagnostic-only fallback that permits an ambiguous pooled global baseline was attempted on the 33 global-fit failures; all 33 produced the full known mechanism and passed the independent verifier. This raises the diagnostic combined recovery to 584/600 = 97.33% (seed-bootstrap 95% CI 96.00%–98.50%). The 16 ambiguous-threshold abstentions remain.

The fallback did not produce candidates on either null family. However, false accepts remain 18/462 = 3.90% on the variance-only null (Wilson 95% CI 2.48%–6.07%) and 20/462 = 4.33% on the correlated variance-only null (Wilson 95% CI 2.82%–6.59%). Combined: 38/924 = 4.11% among tested null proposals. These exceed the frozen 1% false-discovery floor. The fallback is diagnostic only and cannot be substituted for the strict G1 result or counted as a G1 pass. This three-family study must not be conflated with the separate seven-family G1 audit.

### G2 cross-task utility selector — small exploratory result and follow-up

The earlier cross-task utility experiment reported 173/180 = 96.11% exact held-out results across 30 seeds, six held-out compositions per seed. The per-seed bootstrap 95% interval is approximately 92.22%–98.89%. Its comparator reached 160/180 = 88.89% on this separate six-composition task grid. This is a promising selector result, but it does not use the frozen G2 audit's 204 distinct held-out programs, and the interval's lower bound is below 95%.

Draft PR #44 now tests the same cross-task-utility selection rule against the full 204 distinct held-out three-operator programs, using 30 new seeds, 102 training programs, six demonstrations per training program, and eight held-out I/O examples per test program. It separately measures discovery, selection, serialization, reuse, storage, and break-even costs. No result is available yet; the frozen G2 primary result remains failed pending the completed full audit.


### G7 environment manifest — first verified CI capture

Draft PR #47: https://github.com/MukeshFiroda01/wisdom-ai/pull/47  
Workflow run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51315984748  
Artifact: `nra-reproduction-environment` (artifact ID `17655866563`).

The manifest was downloaded and inspected. It records commit `55afdfd93d81aa7b05fff5b79982ca88c5ec3393`, CPython 3.11.18, Linux x86_64 runner, AMD EPYC 7763, four logical CPUs, NumPy 2.4.6, SciPy 1.17.1, and SciPy OpenBLAS 0.3.31.188.0, including BLAS/LAPACK build details. The workflow completed successfully.

This closes an environment-metadata gap in the reproduction kit. It does not constitute independent reproduction; G7 remains open until an external group reproduces the result within ±20%.


## Evidence addendum — 2026-12-23 (new parallel audits inspected)

### G2 cross-task utility selector — full 30-seed result; negative

Draft PR #44: https://github.com/MukeshFiroda01/wisdom-ai/pull/44  
Workflow: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51315469101  
Artifact ID: `17658040543` (`nra-g2-cross-task-utility-generalization`; downloaded and inspected).

The confirmatory-scale exploratory audit completed all 30 seeds × 204 distinct held-out depth-three programs (6,120 task-seed evaluations), using 102 training programs per seed and six training demonstrations per program. The selector retains a macro only when it increases the number of distinct training tasks solved at depth two. Conventional breadth-first synthesis is the comparator.

| Method | Mean exact held-out rate | Seed-bootstrap 95% CI |
|---|---:|---:|
| Conventional BFS depth 3 | 97.84% | 97.60%–98.10% |
| Cross-task utility library | 74.02% | 73.42%–74.54% |

The paired difference (library minus BFS) was −23.82 percentage points (95% CI −24.43 to −23.30). Zero of 30 seeds reached the 95% acceptance floor. Median library setup time was 15,129.6 ms; mean end-to-end cost saving was −358.74 (95% CI −361.21 to −356.22), i.e. substantially more costly than the direct baseline under this benchmark's accounting. The selector's 8-macro median-size result does not rescue generalization. This is a clear negative result for this predeclared selector on the full held-out grid. It does not alter the frozen G2 primary result or the 95% floor; G2 remains failed.

### G4 finite-state composition domain — completed, promising but confounded

Draft PR #45: https://github.com/MukeshFiroda01/wisdom-ai/pull/45  
Workflow: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51315493669  
Artifact ID: `17658611057` (`nra-g4-matched-budget-fsm-domain`; downloaded and inspected).

The 30-seed experiment covers 16 composed tasks per seed and 1,600 held-out sequences per seed. Both routes receive 512 training episodes and 4,096 event symbols per seed. Exact sequence rates were 100.00% for compositional reuse (95% seed-bootstrap CI 100.00%–100.00%), 94.05% for direct RPNI-style state merging (91.56%–95.98%), and 96.44% for direct EDSM (94.57%–97.85%). Fully exact composed-task rates were 100.00%, 79.38%, and 86.04%, respectively.

Critical limitation: equal episode/event-symbol counts are not information-equivalent supervision. The compositional learner receives intermediate-symbol labels; direct learners receive only final outputs. The domain is synthetic deterministic binary Mealy machines. This is one promising candidate domain, not a G4 pass and not sufficient to establish three independent domains. A follow-up must match supervision or explicitly quantify the information advantage before attributing the difference to compositional reuse.

### G5 active-query oracle-cost sensitivity — completed, no gate pass

Draft PR #46: https://github.com/MukeshFiroda01/wisdom-ai/pull/46  
Workflow: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51317162258  
Artifact ID: `17657212404` (`nra-g5-oracle-cost-sensitivity`; downloaded and inspected).

Protocol: 30 seeds × 100 tasks; active, fixed, behavior-uniform, and MDL-behavior policies; 100 held-out examples per task. Active and fixed both achieved 100% held-out exactness. Active used 0.2170 mean oracle queries/task versus 0.2613 for fixed (16.55% query reduction). Measured local wall time was 0.36029 ms/task active versus 0.35713 ms/task fixed; at 0 ms assumed oracle latency the measured cost-saving fraction was −0.895% (95% CI −1.198% to −0.577%). The measured median break-even oracle latency was 0.088 ms/query.

At modeled 1 ms/query, projected saving was 6.47% (95% CI 5.33%–7.66%); at 10 ms it was 14.42% (12.47%–16.38%). These nonzero latency rows are modeled, not measured deployment costs. They cannot establish the frozen G5 floor. The audit itself explicitly records that no modeled scenario passes the gate on its own. **G5 remains failed** until deployment-specific external oracle cost is measured and total end-to-end savings meet the frozen ≥10% point estimate and >5% lower confidence bound.

### Current parallel execution status

- G1 seven-family null audit: regression tests passed on the latest branch revision. The ten-shard retry workflow is queued; its regression job has not yet started. The paired pooled-baseline diagnostic has passed regression but its 10-seed pilot remains queued. No new aggregate or gate status change.
- G2: the 30-seed cross-task utility audit above is complete and negative.
- G4: the finite-state audit above is complete and promising but supervision-confounded; independence review remains open.
- G5: 30-seed oracle-cost sensitivity audit complete; no gate pass.
- G6: repeated-trace denoising regression tests passed; the 30-seed audit job remains queued. No result is available.
- G7: environment manifest capture succeeded, but no external independent reproduction has occurred.

The seven frozen acceptance floors remain unchanged. Workflow success is execution evidence, not scientific gate passage.


### G6 repeated-trace majority denoising — completed 30-seed exploratory result

Draft PR #48: https://github.com/MukeshFiroda01/wisdom-ai/pull/48  
Workflow: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51317826775  
Artifact ID: `17656834136` (`nra-g6-repeated-trace-denoising`; downloaded and inspected).

Protocol: 30 seeds × 20 four-state binary Mealy tasks; 16 episodes × 8 symbols (128 raw event symbols) per method; 100 held-out sequences per task. The denoising condition repeats five selected input sequences three times each plus one extra sequence, majority-votes outputs per position across each triplicate, and trains on the five denoised traces plus the extra trace. The repeated-raw condition uses the same acquisition design without majority voting. The random baseline uses 16 independently sampled input sequences.

For EDSM, exact held-out rates were:

| Acquisition | 0% noise | 1% noise | 5% noise | 10% noise |
|---|---:|---:|---:|---:|
| Random independent raw | 98.35% | 47.21% | 3.11% | 0.00% |
| Repeated raw | 85.89% | 26.38% | 0.00% | 0.00% |
| Repeated majority-denoised | 85.89% | 81.71% | 60.76% | 31.30% |

For the predeclared clean-advantage-retention metric against the same-design prefix-tree baseline, EDSM majority-denoised retention was 95.05% at 1% corruption (95% seed-bootstrap CI 93.53%–96.43%), 70.40% at 5% (67.54%–73.29%), and 36.23% at 10% (32.96%–39.58%). State-merging retention was 95.84%, 73.08%, and 38.05%, respectively. Thus the repeated-majority design is a substantial improvement under this particular noise model and exceeds the 80% retention floor at 1%, but not at 5% or 10%.

This does not replace the frozen G6 random-episode audit: the acquisition design changes input-sequence diversity, and repeated sequences give multiple noisy observations of the same input/output positions. It is exploratory evidence for a noise-mitigation strategy, not a G6 pass. The next useful test is a predeclared repetition/diversity sweep under the same 16-episode budget, with the frozen random design retained as the primary comparator. No gate threshold or official status is changed.


### G6 follow-up work package — fixed-budget repetition/diversity sweep (PR #49; pending CI)

Draft PR: https://github.com/MukeshFiroda01/wisdom-ai/pull/49  
Branch: `research/nra-g6-repetition-diversity-sweep`.

This work package tests repetition factors 1, 2, 4 and 8 under a fixed budget of 16 raw oracle episodes × 8 symbols (128 symbols). It compares raw repeated traces with per-sequence majority-denoised traces across 0%, 1%, 5% and 10% output corruption, using prefix-tree, state-merging and EDSM learners. The experiment uses 30 seeds × 20 tasks/seed and seed-bootstrap intervals. For even-sized voting groups, ties fall back to the first observation to avoid a systematic class-1 bias.

The experiment separates observation budget from learner-input trace count: all methods consume 16 raw episodes, while majority-denoised learners receive 16/factor compressed traces. Unique input-sequence diversity also changes with repetition factor. This is an exploratory design sweep, not a replacement for the frozen G6 random-episode audit. Regression and 30-seed jobs are queued; no result is available yet, and no gate status changes.

### Divide-and-conquer execution note

Work is kept in isolated gate branches and separate jobs. G1 recovery, G1 paired diagnostic, G2 held-out audit, G4 FSM audit, G5 cost sensitivity, G6 denoising and G7 reproduction packaging remain separate work packages. Completed artifacts are recorded independently; queued jobs are not treated as evidence. The G6 PR #49 sweep is a new independent follow-up and does not supersede the existing G6 primary audit.


### G4 equal-supervision control (PR #50; pending CI)

Draft PR: https://github.com/MukeshFiroda01/wisdom-ai/pull/50  
Branch: `research/nra-g4-equal-supervision-control`.

The earlier FSM domain experiment matched episode and event-symbol counts but gave the component-learning route intermediate labels unavailable to direct learners. That is a material supervision confound. The new control gives direct learners paired intermediate/final labels encoded as a four-valued output symbol (`2 × intermediate + final`), then scores the final output projection. The component route still learns each component from its corresponding labels. Both routes receive 512 episodes and 4,096 event-symbol positions per seed. The experiment uses 30 seeds and seed-bootstrap intervals.

This control tests whether the earlier compositional advantage survives when the direct learner also receives intermediate supervision. It remains a synthetic FSM domain and cannot alone satisfy G4's three-independent-domain requirement. Regression and multi-seed jobs are queued; no new result or gate change yet.

### G1 heavy-tail verifier workflow correction

The G1 heavy-tail verifier workflow had a skipped shard job on a pull-request event because its matrix job was guarded by `github.event_name == 'push'`. The workflow now also declares `workflow_dispatch`, and the branch workflow definition was committed at `336356195ef463667f86114b11c768960b67f181`. The prior skipped job is not evidence; a new push-triggered or manual run must complete and its shard artifacts must be inspected before reporting results.


### CI queue snapshot — 2026-12-23 11:52 UTC

- G1 heavy-tail verifier push run `51325525076`: queued at regression-tests; the corresponding pull-request event had previously skipped its matrix job because of the push-only condition. The workflow change now produces a push-triggered run.
- G1 alternative-null audit run `51325539328`: queued. The existing paired-global diagnostic run `51317134223` still has its paired pilot in progress.
- G1 10-shard retry run `51317284896`: regression passed; all ten missing-shard retry jobs remain queued.
- G2 confirmatory run `51317145368`: regression passed; confirmatory-scale audit now in progress. No replacement artifact inspected yet.
- G4 original matched-budget run `51317151951`: regression passed; multi-seed domain audit remains queued.
- G4 equal-supervision control PR #50: regression run `51325391452` and PR test run `51325391410` queued.
- G6 repetition/diversity PR #49: regression run `51324695958` and PR tests `51324695913` queued.
- Ledger test run `51325577465` queued after the latest evidence update.

These are scheduler states, not scientific results. No acceptance gate changes follow from these queue transitions.


### Confirmatory G2 cross-task utility audit — completed 2026-12-23

Workflow: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51317145368  
Artifact ID: `17659158746` (`nra-g2-cross-task-utility-generalization`; downloaded and inspected).

The follow-up ran 30 independent seeds, 102 training programs/seed, 204 distinct held-out programs/seed, six training examples/program, eight held-out examples/program, nine DSL operators, held-out depth 3, and library search depth 2. It used 10,000 seed-bootstrap replicates. The baseline mean exact rate was 97.843% (95% CI 97.598%–98.105%); the cross-task-utility selector was 74.020% (95% CI 73.415%–74.542%). Paired delta was −23.824 percentage points (95% CI −24.428 to −23.301 pp); zero of 30 seeds reached 95%. Mean end-to-end cost saving was −350.91 (95% CI −353.42 to −348.25), with median setup time 15,270.49 ms. This independently reruns the same predeclared selector and confirms the negative direction; it does not replace or improve the frozen primary G2 result. G2 remains failed.

### G6 PR #49 regression failure and correction

The PR #49 main 30-seed audit workflow completed successfully and produced an artifact, but the separate full-suite regression job failed: 551 passed, 3 skipped, 1 failed. The failure was isolated to `test_even_vote_tie_uses_first_observation`: its test RNG alternated on every output symbol, so it generated alternating bits rather than two per-trace observations that tie at every symbol. This was a test-fixture ordering error, not evidence that the majority-vote tie-break implementation was wrong. The fixture now emits eight low random values for the first trace and eight high values for the second, creating a genuine per-position tie; the first observation should win. Correction commit: `b8e88ac0a722f69f1c9e4963e6392bc2cd739b0d`. Await fresh CI on that commit before accepting the PR's regression status. Do not interpret the inherited `nra-g6-repeated-trace-noise-mitigation` artifact as the new repetition/diversity sweep.

### Updated execution state — 2026-12-23 12:05 UTC

- G1 retry run `51317284896`: regression passed; one retry shard completed successfully, three in progress, six queued. No complete 210-shard aggregate yet.
- G1 heavy-tail verifier PR run `51325539325`: regression passed but shard matrix skipped; no heavy-tail verifier result from this run.
- G1 alternative-null run `51325539328`: regression passed but workload-profile, aggregation and shard jobs skipped; no new null audit result.
- G1 paired-global run `51317134223`: paired pilot remains in progress.
- G2 confirmatory run `51317145368`: completed successfully; artifact inspected; negative result above.
- G4 equal-supervision PR #50: regression passed; 30-seed audit queued.
- G6 PR #49: main audit workflow completed, but its full-suite regression failed due to the test fixture described above; correction committed, fresh CI pending.

Scheduler completion is not gate passage. No gate status changes follow from this update.


### G1 workflow dispatch correction — 2026-12-23

Inspection of completed G1 runs showed the heavy-tail and alternative-null matrix jobs were guarded by `if: github.event_name == 'push'`. Merely adding `workflow_dispatch` to the workflow declaration did not enable the matrix jobs for manual dispatch; they were still skipped. Corrected both conditions to allow either push or workflow_dispatch:
- `.github/workflows/nra-g1-heavy-tail-verifier-audit.yml`, commit `ee898bf30f4f886564830324e89e6995e2f06f78`.
- `.github/workflows/nra-g1-alternative-null-audit.yml`, commit `e4ffa96ffe02ca05d5d9dabf093f8225ac0437bf`.

New push-triggered heavy-tail run `51331551535` and alternative-null run `51331561404` were queued at the latest poll. This fixes the dispatch guard but does not yet provide scientific results. Earlier runs `51325539325` and `51325539328` had their respective audit matrix jobs skipped and are not evidence.

### Updated CI snapshot — 2026-12-23 12:25 UTC

- G1 heavy-tail run `51331551535`: regression-tests queued; matrix stage follows regression.
- G1 alternative-null run `51331561404`: workload-profile and regression-tests queued; matrix stage follows regression.
- G1 10-shard retry run `51317284896`: 3 shards completed successfully; 2 in progress; 5 queued. No complete retry set or aggregate yet.
- G1 paired-global diagnostic `51317134223`: paired-pilot still in progress.
- G2 confirmatory run `51317145368`: complete and artifact inspected; negative result recorded above.
- G4 equal-supervision control PR #50: regression passed; multi-seed job remains queued.
- G6 repetition/diversity PR #49: full pytest suite passed on corrected commit `b8e88ac0a722f69f1c9e4963e6392bc2cd739b0d`; primitive regression is in progress; 30-seed audit is queued. This corrects the earlier failing fixture, but the scientific sweep has not yet run.
- Evidence-ledger update commit `3004fc2a4e36a93e743db4642c4b55e25c3f0661` has its tests queued.

All statuses above are workflow states. No scientific gate status changes follow from them.


### G5 memory-profile workflow correction — 2026-12-23

The G5 version-space peak-memory workflow run `51317162158` had a green overall conclusion because regression passed, but its `heap-profile` job was skipped. Inspection found two causes: its push branch filter named `research/nra-g5-peak-memory-profile` rather than the active `research/nra-g5-oracle-cost-sensitivity` branch, and the job was push-only. Updated `.github/workflows/nra-g5-memory-profile.yml` to include the active branch and permit workflow_dispatch as well as push. Commit: `08c473600882b84d9750e8ef418e2c9daca367ba`. New memory-profile runs `51331830961` and `51331819439` were queued; no memory artifact has been produced yet. The earlier green run is not evidence of a completed memory profile.

### G1 manual-dispatch guard follow-up

Further inspection of `.github/workflows/nra-g1-alternative-null-audit.yml` found three separate push-only guards (workload profile, shard matrix, and aggregation). The prior correction changed only the first occurrence; the remaining two still prevented manual-dispatch execution. All three guards are now updated to allow push or workflow_dispatch. Commit: `b5539f3d52580f8951c7195f84d9b8e076d80307`. The push-triggered rerun should now exercise the workload, shards and aggregation after regression succeeds. No new G1 artifact is available yet.

### Latest execution queue — 2026-12-23 12:27 UTC

- G1 heavy-tail verifier run `51331565662`: queued. Its prior run on the earlier commit was also queued; no completed shard artifact yet.
- G1 alternative-null run `51331565591`: regression in progress; workload-profile skipped on the earlier commit because its guard was not yet fixed. A corrected workflow commit has now been pushed; await the subsequent run.
- G1 10-shard retry run `51317284896`: 3 of 10 retry shards complete; 2 in progress; 5 queued.
- G1 paired-global diagnostic `51317134223`: still in progress.
- G4 equal-supervision control: regression passed, multi-seed audit remains queued.
- G6 repetition/diversity: corrected commit has full pytest success; primitive tests in progress and audit queued.
- G5 memory profile: corrected branch filter and job guard committed; two new profile runs queued.

No gate status changes follow from these queue updates.


### G4 equal-supervision control — 30-seed artifact inspected

Draft PR #50: https://github.com/MukeshFiroda01/wisdom-ai/pull/50  
Workflow: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51325391452  
Artifact ID: `17662747751` (`g4-equal-supervision-control`; downloaded and inspected).

Protocol: 30 independent seeds; 512 training episodes and 4,096 event-symbol positions per route/seed; 1,600 held-out sequences per seed; direct learner receives paired intermediate/final output labels encoded as `2*intermediate+final`; 10,000 seed-bootstrap replicates. Results:

| Method | Exact held-out sequence rate (95% seed-bootstrap CI) | Exact composed-task rate (95% CI) |
|---|---:|---:|
| Compositional reuse | 100.00% (100.00–100.00) | 100.00% (100.00–100.00) |
| Direct RPNI, equal supervision | 96.25% (94.75–97.53) | 85.00% (80.21–89.38) |
| Direct EDSM, equal supervision | 98.04% (96.93–98.88) | 90.42% (86.88–93.54) |

A paired seed-bootstrap comparison derived from the per-seed artifact rows (10,000 replicates, seed 20281230) gives compositional-minus-direct sequence-rate deltas of +3.75 pp (95% CI +2.48 to +5.20) versus RPNI and +1.96 pp (+1.11 to +3.10) versus EDSM. Exact-task-rate deltas are +15.00 pp (+10.63 to +19.79) and +9.58 pp (+6.67 to +12.92), respectively. Compositional reuse won on 25/30 seeds versus RPNI and 24/30 versus EDSM, with no direct-learner wins in either comparison.

This is materially stronger evidence that component reuse can help even when direct learners receive both supervision channels. It remains one synthetic deterministic binary Mealy domain; the direct learner uses a four-valued joint label while the component route learns two binary component labels, so representation/inductive-bias differences remain. It cannot satisfy the frozen three-independent-domain G4 floor. A follow-up code commit adds paired comparisons directly to the benchmark output and tests: `040cd1e87805b19d26bb626eede145c0ced794f1` and `b3be097d2b5dc3b7bc1d697b76b4255576acfc7a`; fresh CI and artifact are pending. G4 remains open.

### G6 fixed-budget repetition/diversity sweep — 30-seed artifact inspected

Draft PR #49: https://github.com/MukeshFiroda01/wisdom-ai/pull/49  
Workflow: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51330847784  
Artifact ID: `17662677126` (`nra-g6-repetition-diversity-sweep`; downloaded and inspected).

Protocol: 30 seeds × 20 four-state deterministic binary Mealy tasks/seed; 16 raw oracle episodes × 8 symbols = 128 raw event-symbol positions per condition; 100 held-out sequences/task; output noise 0%, 1%, 5%, 10%; repetition factors 1, 2, 4, 8; prefix-tree, state-merging and EDSM learners; 10,000 seed-bootstrap replicates. All conditions retain the same raw observation budget, but the number of unique input sequences falls from 16 to 8, 4 and 2 as repetition increases. Majority-denoised learners receive 16/factor compressed traces.

EDSM majority-denoised exact held-out rates by repetition factor were:

| Noise | 1× (16 unique) | 2× (8 unique) | 4× (4 unique) | 8× (2 unique) |
|---|---:|---:|---:|---:|
| 0% | 98.21% | 82.10% | 60.87% | 40.80% |
| 1% | 47.37% | 51.69% | 60.25% | 40.80% |
| 5% | 2.64% | 12.68% | 50.52% | 40.80% |
| 10% | 0.00% | 1.50% | 32.44% | 38.66% |

For factor 4, EDSM's clean-advantage retention against the same-design prefix-tree baseline was 98.98% at 1% noise (95% CI 98.05–99.75), 82.57% at 5% (80.08–85.02), and 52.68% at 10% (47.98–57.44). Thus a fourfold repetition design narrowly clears the 80% retention floor at 5% corruption in this exploratory setting, but fails it at 10%; factor 1 and 2 perform much worse at 5–10%. The acquisition-diversity trade-off is substantial: clean EDSM exactness falls from 98.21% with 16 unique sequences to 60.87% with four. This supports targeted denoising under moderate noise, not a general robustness claim. It is an exploratory sweep, not a replacement for the frozen primary G6 audit; G6 remains failed.

The corrected PR #49 commit `b8e88ac0a722f69f1c9e4963e6392bc2cd739b0d` has a successful full pytest run and successful regression plus multi-seed sweep jobs. The broader primitive-test workflow was still in progress at the latest check.

### G5 version-space peak-memory profile — 30-seed artifact inspected

Workflow: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51331819439  
Artifact ID: `17662809137` (`nra-g5-version-space-peak-memory-30-seed`; downloaded and inspected).

Protocol: 30 seeds × 100 tasks/seed; active, fixed, behavior-uniform and MDL-behavior policies. Active versus fixed exact held-out task rate remained identical (delta 0.00). Active policy mean end-to-end wall-time saving was 1.06% (paired seed-bootstrap 95% CI 0.80–1.35%); CPU saving was 1.04% (0.77–1.33%); oracle-query saving was 14.61% (12.61–16.68%). Mean peak Python heap was 31,192 bytes/task active (95% CI 30,194–32,165) versus 31,096 fixed (30,133–32,017), effectively no mean heap reduction. Maximum observed task peak was 207,392 bytes active versus 280,016 fixed. Important scope limitation: `tracemalloc` measures incremental Python heap and excludes native NumPy allocations and OS RSS. This does not approach G5's 10% end-to-end saving floor and does not establish a memory advantage; G5 remains failed.

### Updated CI execution snapshot — 2026-12-23 13:00 UTC

- G1 retry run `51317284896`: all 10 missing-shard retry jobs completed successfully; `aggregate-complete-210` remains queued. The aggregate is not yet available.
- G1 heavy-tail verifier run `51325525076`: 12/30 shard jobs succeeded, 3 are in progress, 15 queued; no complete aggregate.
- G1 alternative-null push run `51331888173`: queued after the workflow guard correction; the latest pull-request run skipped workload/shard/aggregation stages by design.
- G1 paired-global diagnostic job `158546105153` was cancelled; a rerun request was accepted, but no rerun result/artifact yet.
- G4 equal-supervision first 30-seed artifact inspected as above. A follow-up commit adds paired seed-bootstrap deltas to the benchmark; fresh PR checks `51337608170`, `51337608270`, and `51337608304` are queued.
- G6 repetition/diversity 30-seed audit completed successfully; full pytest passed on corrected commit; primitive-test workflow still in progress.
- G5 memory-profile run `51331819439` completed successfully and artifact inspected; another run `51331830961` had its heap-profile job skipped, so only the successful artifact is used.

These results and CI transitions do not change the frozen gate thresholds or official statuses. No PRs were merged.


### G1 zero-proposal aggregation defect and correction

The 210-shard downloader completed successfully in retry workflow `51317284896`: 213 original artifacts plus 10 retry artifacts were examined; exactly 210 validated family/seed JSON shards were selected and written. The subsequent aggregation job failed with `ValueError: at least one seed has no independently tested null proposals`. This is a valid zero-denominator case, not a missing shard and not a zero false-discovery observation.

The aggregation was corrected to preserve `null` for per-seed rates where tested proposals are zero, compute the pooled false-acceptance ratio from total accepts/total tested, and perform a seed-cluster bootstrap of that pooled ratio by resampling paired numerator/denominator counts. Bootstrap replicates with zero pooled denominator are excluded only if at least 95% of requested replicates remain valid; otherwise aggregation fails explicitly. The mean of defined per-seed rates is retained with counts of defined/undefined seeds. A regression test now covers one zero-tested seed and confirms that it remains undefined while pooled inference uses the other seeds.

Commits: aggregator `7280fb9583d7cf3cf8c9282241e5404646fc1a74`; test `9098a4d2ded191f69036ed8c9b4b99ffebf70870`; workflow trigger update `74f76dd5626c105662023aa32091328e456cbc8e`. The rerun `51338481255` is queued; its full 10-shard retry and aggregate must complete before the new aggregate is accepted. No null rate has been reported from the failed aggregation.

### G4 paired comparison code-test correction

The first follow-up run on commit `b3be097d2b5dc3b7bc1d697b76b4255576acfc7a` failed only because the new test asserted the wrong result key (`mean_exact_composed_task_rate` instead of the actual `exact_composed_task_rate`). The benchmark summary key is correct; the test was corrected in commit `2e1b0a532cfb4080ce8440354655efcfae53fa5f`. Fresh PR regression and full pytest checks are pending/queued; the previous scientific artifact remains valid as exploratory evidence, but paired comparisons are being added to the benchmark output for a reproducible rerun.

### G7 external reproduction handoff

Added `research/nra_event/INDEPENDENT_REPRODUCTION_GUIDE.md` to the G7 branch, with exact commit pins and reproduction commands for G1, G2, G4, G5 and G6, environment capture instructions, reporting fields, and the independent-group acceptance rule. Guide commits: `012083cf177fc1323d487f74c959542b478597be`, corrected SHA pins `b8a06b667366d1dd16cc0ea93cff2e1b88a7e8ad`, command formatting `72e288bcfbc714ee1f9b10a23ab9f924d4f12e13`, final formatting `b1694e1c3b1cdc7b14e09319c5383affc411906c`. PR #47 remains open and unmerged. This is a handoff package, not an external reproduction; G7 remains open.

### Latest queue snapshot — 2026-12-23 13:05 UTC

- G1 retry/aggregation rerun `51338481255`: regression queued; the corrected 10-shard rerun and zero-denominator-safe aggregate have not completed.
- G1 alternative-null full-matrix run `51331888173`: workload profile and regression succeeded; 210 family/seed matrix jobs were queued. A newer branch update has queued another run `51338472073`.
- G1 heavy-tail verifier run `51325525076`: 12/30 shard jobs completed successfully, 4 in progress, 14 queued; no complete aggregate. The paired-global pilot rerun was accepted and is in progress.
- G4 equal-supervision PR #50: corrected test/paired-CI commit `2e1b0a532cfb4080ce8440354655efcfae53fa5f` has fresh PR checks queued/pending. The earlier failure was the test field-name mismatch described above.
- G6 repetition/diversity PR #49: 30-seed audit and full pytest passed on `b8e88ac0a722f69f1c9e4963e6392bc2cd739b0d`; primitive-wide test workflow remains in progress.
- G5 memory profile artifact `17662809137` inspected; it confirms only ~1.06% mean end-to-end wall saving (95% CI 0.80–1.35%) and no mean Python-heap reduction. G5 remains failed.
- G7 guide commit `b1694e1c3b1cdc7b14e09319c5383affc411906c` has fresh CI queued; no independent external group is recorded.

All gate floors remain frozen. No PRs were merged and no gate status was upgraded.


### Confirmatory reruns and corrected execution snapshot — 2026-12-23 13:10 UTC

#### G4 equal-supervision control — fresh paired-artifact rerun

PR #50; workflow run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51337897376  
Artifact ID: `17666140148` (`nra-g4-equal-supervision-control`; downloaded and inspected).  
Code commit: `2e1b0a532cfb4080ce8440354655efcfae53fa5f`.

The corrected 30-seed multi-seed job completed successfully and emitted the paired-comparison artifact. Protocol remains 512 episodes and 4,096 event-symbol positions per route/seed, 1,600 held-out sequences per seed, and 10,000 seed-bootstrap replicates. Results:

| Method | Exact sequence rate (95% seed-bootstrap CI) | Exact composed-task rate (95% CI) | Median setup |
|---|---:|---:|---:|
| Compositional reuse | 100.00% (100.00–100.00) | 100.00% (100.00–100.00) | 4.16 ms |
| Direct RPNI, equal supervision | 96.25% (94.75–97.53) | 85.00% (80.21–89.38) | 8.12 ms |
| Direct EDSM, equal supervision | 98.04% (96.93–98.88) | 90.42% (86.88–93.54) | 14.06 ms |

Paired compositional-minus-direct exact-sequence differences were +3.75 pp (95% CI +2.48 to +5.20) against RPNI and +1.96 pp (+1.11 to +3.10) against EDSM. Exact composed-task differences were +15.00 pp (+10.63 to +19.79) and +9.58 pp (+6.67 to +12.92), respectively. Compositional reuse won on 25/30 seeds against RPNI and 24/30 against EDSM, with no direct-learner wins. This corroborates the earlier equal-supervision result, but remains one synthetic deterministic binary Mealy domain; joint-label versus component-label representation is still a possible inductive-bias difference. G4 remains open because three independent domains are required. The separate full pytest run `51337897283` was still queued at this snapshot.

#### G2 cross-task utility confirmatory rerun — independently inspected

Workflow run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51317145368  
Artifact ID: `17659158746` (`nra-g2-cross-task-utility-generalization`; downloaded and re-inspected).

The 30-seed rerun covers 6,120 task-seed evaluations (204 held-out programs/seed). Conventional baseline exact rate was 97.843% (95% CI 97.598–98.105%); cross-task-utility selector exact rate was 74.020% (95% CI 73.415–74.542%). Paired delta was −23.824 pp (95% CI −24.428 to −23.301); zero of 30 seeds reached the 95% floor. Mean end-to-end cost saving was −350.91 (95% CI −353.42 to −348.25), with median setup 15,270.49 ms. The artifact explicitly limits the claim to the supplied nine-operator DSL and predeclared three-operator motif family; it is not open-world primitive invention. This confirms the negative direction of the selector audit; G2 remains failed.

#### Current Actions snapshot

- G1 zero-proposal-safe retry/aggregation run `51338481255`: regression job queued; no corrected aggregate yet.
- G1 alternative-null matrix run `51331888173`: workload profile and regression passed; all 210 matrix jobs queued. Newer run `51338472073` has workload-profile and regression queued.
- G1 heavy-tail verifier run `51325525076`: 16/30 shard jobs completed successfully, 2 in progress, 12 queued; no complete aggregate.
- G1 paired-global diagnostic run `51317134223`: paired pilot in progress; regression passed.
- G4 equal-supervision PR #50: regression and multi-seed audit passed in `51337897376`; separate pytest run `51337897283` queued.
- G6 repetition/diversity PR #49: corrected 30-seed audit and full pytest passed; primitive-wide test workflow `51330847773` completed successfully.
- G7 reproduction guide PR #47: pytest `51338794583` passed; environment capture `51338794549` remained queued.
- All listed PRs remain open and unmerged. These CI outcomes do not change gate status.

Official gate statuses remain: G1 failed, G2 failed, G3 passed only within the bounded nine-operator DSL, G4 open, G5 failed, G6 failed, G7 open. No acceptance floor has changed.


### G4 dispatch-policy domain — 30-seed result inspected; artifact serialization defect found

PR #31: https://github.com/MukeshFiroda01/wisdom-ai/pull/31  
Push workflow: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51225067950  
Artifact ID: `17620281569` (`nra-g4-intervention-policy-30-seed`; downloaded and inspected).

Protocol: 30 independent seeds; observational and randomized-intervention sample sizes matched at 250, 1,000 and 4,000; 5,000 held-out jobs per seed/condition; 10,000 seed-bootstrap replicates. Historical server assignment depends on latent job difficulty and job size, while randomized assignment is independent of both. The learned dispatch policy observes job size only. The metric is held-out expected policy-regret reduction.

| Matched sample size | Mean relative regret reduction | 95% seed-bootstrap CI | Seeds improved |
|---:|---:|---:|---:|
| 250 | 92.12% | 86.75%–96.58% | 30/30 |
| 1,000 | 98.58% | 97.93%–99.14% | 30/30 |
| 4,000 | 99.58% | 99.39%–99.74% | 30/30 |

This is a strong result for the declared synthetic dispatch setup. It is not evidence of a deployed scheduling benefit or general causal discovery. During artifact inspection, a serialization defect was found: the output file ended with the literal characters `\\n` rather than a newline, making the downloaded artifact invalid JSON until those trailing characters were removed. The benchmark computation itself was parseable after that narrow repair, but the artifact must be regenerated after fixing serialization before it is treated as a clean reproducibility artifact.

On 2026-12-23, PR #31 was updated:
- Script commit `fbec116a39d8e47ec411cbde294fe518c8decc73` changes the artifact suffix to a real newline.
- Test commit `fae760c659d31897fa851b6b7a56c4a0c825e741` adds a CLI-level regression test that runs a small deterministic audit and verifies the saved file ends in a newline and parses with `json.loads`.
- Fresh PR workflow run `51340287923` was queued at the latest check. Await both regression and a fresh push-triggered 30-seed artifact before accepting the repaired output.

This supplies a third distinct synthetic task design alongside the FSM composition and temporal system-identification studies. However, these are separate task-specific benchmark procedures, not yet a demonstrated single NRA discovery-and-reuse mechanism transferred unchanged across three domains. Therefore the three-domain evidence is promising but does not by itself satisfy G4's cross-domain transfer claim. G4 remains open.



### Fresh continuation check — 2026-12-23 13:20 UTC

#### G4 temporal intervention domain — confirmatory matched-sample artifact re-inspected

PR #27; run `51132785348`; artifact ID `17579281536`. The downloaded JSON parses cleanly and the protocol is 30 independent seeds, 2,000 observational rows, 2,000 independent interventional test rows, and intervention training sizes 250, 1,000, 4,000. The primary comparison is correctly sample-matched observational-only OLS versus intervention-only OLS, using the same estimator and equal training-row counts.

| Intervention training rows | Mean matched interventional RMSE reduction | 95% seed-bootstrap CI |
|---:|---:|---:|
| 250 | 43.49% | 43.12%–43.85% |
| 1,000 | 43.61% | 43.25%–43.95% |
| 4,000 | 43.64% | 43.29%–43.98% |

The model estimates a known one-step linear transition under latent disturbance confounding. It is a synthetic temporal system-identification task, not physical plant validation. The benchmark's own domain note explicitly says the estimator is still OLS and the task semantics/intervention protocol differ from the static regression domain. This is useful evidence for intervention-based identification, not yet evidence of a common NRA-discovered reusable primitive.

#### G4 dispatch-policy artifact repair — checks

PR #31 head `fae760c659d31897fa851b6b7a56c4a0c825e741`. The fresh PR workflow run `51340287923` completed with regression success; its multi-seed job was skipped because this was a pull-request event. The push-triggered full 30-seed rerun `51340281615` was queued at this snapshot. The previous artifact (run `51225067950`) had the documented invalid JSON suffix. The repaired artifact must be obtained from the new push run before the result is counted as reproducible. The CLI serialization regression test passed in the PR regression job.

#### Queue refresh

- G1 zero-proposal-safe retry/aggregation `51338481255`: regression passed; retry matrix had 1 shard in progress and 9 queued. No aggregate yet.
- G1 alternative-null matrix `51331888173`: workload profile/regression passed; 4 shards completed, 4 in progress, 22 queued at this snapshot. Newer run `51338472073` still had its initial workload-profile and regression jobs queued.
- G1 heavy-tail verifier `51325525076`: regression passed; 18/30 shards completed, 1 in progress, 11 queued. No full aggregate.
- G1 paired-global diagnostic `51317134223`: regression passed; paired pilot still in progress.
- G4 equal-supervision PR #50: pytest `51337897283` now passed; the multi-seed audit had already passed. This remains one synthetic FSM domain.
- G7 environment capture `51338794549` and pytest `51338794583` both passed.
- Evidence-ledger branch update at commit `770629cc9cfb58713351fcefea2c1e1fcb0ccb61` triggered its own tests and primitive-wide CI; the newest primitive-wide run `51340366153` was in progress and standard tests `51340365797` were queued.

Official statuses unchanged: G1 failed; G2 failed; G3 passed only within bounded nine-operator DSL; G4 open; G5 failed; G6 failed; G7 open. All PRs remain unmerged. No threshold or pass criterion changed.



### PR validation refresh — 2026-12-23 13:22 UTC

- G1 branch PR-triggered workflows `51338497148` (heavy-tail verifier) and `51338497102` (alternative-null audit) both completed regression tests successfully. Their expensive push-only shard/aggregate jobs were skipped on the PR event; this is not an audit completion.
- G1 branch primitive-wide test workflow `51338497095` remained in progress.
- G1 retry push run `51338481255`: regression passed; retry shards still queued/in progress, with only the heteroskedastic-correlated seed-20270108 shard newly completed and uploaded (artifact `17667741705`). The zero-proposal-safe aggregate has not run yet.
- G1 heavy-tail push run `51325525076`: 20 of 30 shard artifacts are now visible; remaining jobs have not all completed, so no 30-seed aggregate is available.
- G1 alternative-null matrix run `51331888173`: four shard artifacts visible; most of the 210 family/seed matrix remains queued or in progress. No aggregate.
- G4 dispatch-policy PR #31: the new CLI serialization regression passed in PR workflow `51340287923`; its full multi-seed job was skipped on PR event. Push-triggered 30-seed run `51340281615` remains queued, so the repaired artifact has not yet been independently inspected.
- G4 equal-supervision pytest `51337897283` and G7 environment capture `51338794549` plus pytest `51338794583` all passed.
- Evidence-ledger update commit `870626eae5a1ddee37384267cd9012c3561ff2b2` is on the existing research evidence branch; its primitive-wide CI remains in progress/queued.

No scientific gate status changed. All G1 shard and G4 repaired-artifact statements remain pending the actual complete artifact and aggregate, not merely regression success.


### Completed G1/G4 artifact inspections — 2026-12-23 14:25 UTC

#### G1 heavy-tail verifier — complete 30-seed artifact set

Workflow run: `51325525076`  
Branch commit: `336356195ef463667f86114b11c768960b67f181`  
Artifacts: all 30 predeclared seeds, 20 tasks per family per seed; all 30 seed ZIPs downloaded and JSON-parsed. The final seed artifact (20270129) was retrieved by filtering the workflow's artifact list by its exact name because the listing's first page did not include it.

Protocol: train size 500, validation size 2,000, standardized Student-t noise (df=3), correlated context features 0 and 5 (rho=0.85), predeclared alpha 0.05. Full mechanism recovery requires exact gate feature/supports, threshold within fixed 0.1 absolute tolerance, coefficients within fixed 0.1 absolute tolerance, and independent held-out verifier acceptance.

| Family / measure | Numerator / denominator | Result | Seed-cluster bootstrap 95% CI |
|---|---:|---:|---:|
| True-switch full mechanism recovered | 551/600 requested tasks | 91.83% | 89.17%–94.33% |
| Variance-only null false acceptance among tested proposals | 18/462 | 3.90% | 2.29%–5.75% |
| Distinct correlated-variance null false acceptance among tested proposals | 20/462 | 4.33% | 2.81%–5.90% |

For true-switch tasks, 551 candidates were proposed, 49 tasks abstained, and all 551 proposals passed the verifier and matched the full mechanism. Report the 91.83% full-recovery rate against all 600 requested tasks; do not hide abstentions by using only proposed candidates as denominator.

For the two null families, false acceptance is reported among independently tested proposals, not as an unconditional task rate. The 1% false-discovery floor is missed in both families. This run independently reproduces the earlier heavy-tail direction and does not pass G1.

#### G1 alternative-null matrix — all 210 shards aggregated

Workflow run: `51338481255`  
Branch commit: `74f76dd5626c105662023aa32091328e456cbc8e`  
Aggregate artifact: `17670334216`, `nra-g1-alternative-null-aggregate-complete-210`  
Artifact ZIP SHA-256: `f66277b3c00fd9fb80d10fe07c62eb392a54695b393549561c5cdde83dc5c07e`  
Protocol: 30 seeds × 7 families = 210 shards; all 210 validated; 20,000 seed-cluster bootstrap replicates. The zero-proposal-safe aggregator completed successfully. Per-seed rates with zero tested proposals remain null/undefined rather than being silently converted to zero.

The six alternative-null families are:

| Null family | False accepts / tested | Pooled rate | Seed-cluster bootstrap 95% CI |
|---|---:|---:|---:|
| Homoskedastic correlated | 4/53 | 7.55% | 1.72%–15.91% |
| Heteroskedastic independent | 21/448 | 4.69% | 2.80%–6.80% |
| Heteroskedastic correlated | 18/479 | 3.76% | 2.08%–5.70% |
| Smooth nonlinear | 94/94 | 100.00% | 100.00%–100.00% |
| Heavy-tail contamination | 33/408 | 8.09% | 5.34%–11.06% |
| High-dimensional selection | 6/87 | 6.90% | 2.11%–12.94% |
| Combined six-family mixture | 176/1,569 | 11.22% | 9.82%–12.70% |

The combined mixture is a predeclared six-family stress mixture, not a universal deployment FDR estimate. Family-specific rates and denominators must remain visible. Two p-values were unavailable; the aggregator explicitly records these separately. Five seed-level homoskedastic-correlated rates were undefined because those seeds had zero tested proposals; these are not treated as zero false discoveries.

The smooth-nonlinear null is especially adverse: every tested proposal was accepted. The full alternative-null matrix therefore provides strong evidence that the current verifier/discovery pipeline is not sufficiently selective. G1 remains failed.

The separate `true_switch` family in this alternative-null workflow is a positive-control / training-reuse diagnostic, not the heavy-tail full-mechanism recovery measure above. Do not conflate its acceptance rate with exact mechanism recovery or with null FDR.

#### G4 dispatch-policy domain — repaired 30-seed artifact inspected

Push workflow run: `51340281615`  
Artifact ID: `17668789530`, `nra-g4-intervention-policy-30-seed`  
Artifact ZIP SHA-256: `c8176b3af2fdbcc76487a08fa7fc289675ec033a3725411bb4740d5c56c182da`  
The fresh artifact parses as strict JSON without repair, confirming the serialization fix and CLI regression.

Protocol: 30 independent seeds; matched observational/intervention sample sizes 250, 1,000 and 4,000; 5,000 held-out jobs per seed/condition; 10,000 seed-bootstrap replicates. Historical server assignment depends on latent difficulty plus job size; randomized intervention assignment is independent of both. The policy sees job size only. Primary metric is held-out expected policy-regret reduction.

| Matched sample size | Mean relative regret reduction | 95% seed-bootstrap CI | Seeds improved |
|---:|---:|---:|---:|
| 250 | 92.12% | 86.75%–96.58% | 30/30 |
| 1,000 | 98.58% | 97.93%–99.14% | 30/30 |
| 4,000 | 99.58% | 99.39%–99.74% | 30/30 |

This is a strong result for the synthetic dispatch-policy task and confirms the repaired artifact is reproducible within the same project environment. It remains a task-specific per-arm OLS procedure, not the common NRA discovery/reuse algorithm required for cross-domain transfer. It does not independently establish a real scheduling benefit. G4 remains open.

#### Official status after these inspections

No gate status changes:
- G1 failed: full recovery and false-discovery floors missed.
- G2 failed.
- G3 passed only within the bounded nine-operator DSL.
- G4 open: domain-specific results exist, but no single unchanged discovery/reuse mechanism has transferred across all required domains.
- G5 failed.
- G6 failed.
- G7 open: external independent reproduction still absent.

No acceptance floor, benchmark threshold, or denominator was relaxed. No PR was merged.


### Follow-up verification — paired G1 global-abstention diagnostic timeout

Workflow run `51317134223`, PR #43, did not produce a benchmark artifact. Its single `paired-pilot` job was cancelled at the 60-minute timeout while executing the 10-seed × 7-family pilot; the artifact upload step found no output file. The regression job had passed. This is a runtime/partitioning failure, not a scientific result. The pilot must be split into seed shards with a deterministic seed-level aggregate before it can be interpreted. No paired diagnostic result is currently accepted.


### G1 paired global-abstention pilot — timeout diagnosis and sharded rerun implementation

Original run `51317134223` / job `158600701623` was cancelled after 60 minutes while running 10 seeds × 7 families × 5 tasks in one process. Its output file did not exist, so no benchmark artifact was uploaded and no paired result is accepted.

PR #43 was updated to partition the same predeclared 10-seed pilot into one seed per job. Each shard retains all seven families and five tasks/family, and writes a seed-identified JSON artifact. A new aggregator validates exact seed coverage, rejects duplicate/missing seeds, preserves zero-denominator rates as undefined, computes seed-cluster bootstrap intervals, and reports paired permissive-minus-strict differences. The workflow now has a separate aggregate job requiring all ten shard artifacts. Push and pull-request concurrency groups were separated so PR validation no longer cancels the push-triggered benchmark.

Latest implementation commit: `34205822994ef73aa5042c63b146c308d765e534`.  
New workflow runs on that commit: push run `51355695435`, PR run `51355708773`; both were queued at the latest snapshot. The full repository pytest runs and primitive tests were also queued. This is an implementation repair, not an experiment result. Await successful regression, all ten shards, and the complete aggregate before interpreting the diagnostic.
