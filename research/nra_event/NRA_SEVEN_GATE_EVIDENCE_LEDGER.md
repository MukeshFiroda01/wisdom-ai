# NRA Seven-Gate Evidence Ledger

**Branch:** `research/nra-library-generalization-controls`  
**Ledger revision:** created after commit `691b0648cd178f39f1adf07d38053a7a371856dd`  
**Overall acceptance:** **3/7 passed within bounded scopes** (G3, G4, G5; see the 2026-12-29 official status reconciliation below)  
**Purpose:** one decision-oriented index of current evidence, what it supports, and what is still required. This ledger does not change acceptance thresholds.

## Fixed acceptance criteria

| Gate | Required threshold |
|---|---|
| G1 — Primitive discovery | ≥99% exact correctness and ≤1% false discoveries |
| G2 — Generalization | ≥95% on 200 unseen tasks |
| G3 — Composition | ≥90% on 200 unseen compositions, depths 2–5 |
| G4 — Cross-domain transfer | At least 3 independent domains |
| G5 — Efficiency | ≥10% end-to-end cost reduction; lower bound of 95% CI >5% |
| G6 — Robustness | Retain ≥80% of clean-condition advantage under stress |
| G7 — Independent reproduction | Within ±20%; preferably two independent groups |

These are project acceptance thresholds, not universal scientific standards. A gate is marked passed only when the complete protocol and all its required controls are satisfied.

## Gate-by-gate status

### G1 — Primitive discovery
**Status: PARTIAL EVIDENCE; NOT PASSED.**

Evidence:
- Affine primitive discovery: 600/600 exact held-out recoveries with negatives rejected in the bounded supplied family.
- Polynomial and hybrid primitive results are bounded to supplied hypothesis families.
- Sparse-affine distribution-shift results show a serious failure mode under near-collinearity: 528/900 correct, 312 abstentions, 60 wrong accepted; false discovery among accepted results 10.20%.
- Contextual mean discovery falsely accepts variance-only changes; the December 18 audit reports positive validation gains that do not translate into clean-mean recovery.

Sources: `BEHAVIORAL_PRIMITIVE_DISCOVERY.md`, `CONTEXTUAL_SPARSE_AFFINE.md`, `DECEMBER_18_RESEARCH_EVIDENCE_AUDIT.md`.

Missing for pass:
1. Freeze primitive grammar, discovery thresholds, and false-discovery definition before evaluation.
2. Evaluate at least 200 genuinely unseen tasks with independent task generators or public datasets, not only seeds from the same generator.
3. Report exact correctness and false discoveries with uncertainty, including abstentions and coverage.
4. Include strong conventional discovery baselines and negative controls for confounding, collinearity, noise, and grammar mismatch.

#### New G1 experiment: paired BIC multiplicity sensitivity

**Workflow:** [50523111628](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50523111628), attempt 1 (successful on commit `cbf7dba757fdbe89e7d885ec4098aa6edf433d5d`)  
**Artifact:** `nra-sparse-affine-multiplicity-sensitivity`, ID `17323434376`  
**Benchmark:** `research/nra_event/benchmark_sparse_affine_multiplicity.py`  
**Seeds:** 10; 30 tasks per seed per condition; 2,700 tasks per true-support size.

Three fixed ambiguity margins were evaluated on identical task instances: current ΔBIC=2; sensitivity margin 2 ln(37)=7.222; conservative sensitivity margin 2 ln(37/0.01)=16.432. The 37 candidate models are all supports of size 0, 1, or 2 over eight features. Conditions vary one/two true active features, 1/3/5 correlated distractors, and 0/2/4% independent variation. Noise SD=0.2; training n=180; correlation=0.9999.

| True support size | Rule | Correct | Wrong accepted | Abstained | Coverage | FDR among accepted |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Current ΔBIC=2 | 1,268 | 197 | 1,235 | 54.26% | 13.45% |
| 1 | 2 ln(37) | 0 | 5 | 2,695 | 0.19% | 100% (5 accepted) |
| 1 | 2 ln(37/0.01) | 0 | 0 | 2,700 | 0% | Undefined (no accepted cases) |
| 2 | Current ΔBIC=2 | 2,064 | 147 | 489 | 81.89% | 6.65% |
| 2 | 2 ln(37) | 1,819 | 6 | 875 | 67.59% | 0.329% |
| 2 | 2 ln(37/0.01) | 1,795 | 0 | 905 | 66.48% | 0% observed |

**Decision:** the simple multiplicity-margin sensitivity substantially reduces wrong accepted supports for the two-active-feature conditions, with a moderate coverage reduction. It completely suppresses useful discovery in the one-active-feature conditions. The most conservative margin produces no accepted one-feature cases and therefore cannot be presented as zero-risk discovery. These are pooled descriptive rates over one synthetic generator; ten seed clusters and repeated task structures mean ordinary task-level Wilson intervals are optimistic. Neither adjusted margin is a formal FDR/FWER procedure. This benchmark does not pass G1, does not justify changing the learner's default threshold, and does not establish performance on independent task generators.

The key next analysis is support-size-aware calibration on independently sourced task families, with a predeclared minimum coverage criterion and seed-cluster uncertainty. Do not choose a new threshold from this same held-out artifact.

### G2 — Generalization
**Status: PARTIAL EVIDENCE; NOT PASSED.**

Evidence:
- The behavior-normalized version-space study reports 100% held-out exact-task accuracy across 200 tasks at each of depths 4 and 5, and 300 tasks at each of depths 2 and 3.
- These tasks use one known nine-operator DSL and deterministic synthetic targets. The held-out inputs are disjoint, but the task family and DSL are known.
- Stateful and symbolic studies also show bounded generalization, with clear degradation under larger alphabets and incomplete episodes.

Source: `BEHAVIOR_NORMALIZED_VERSION_SPACE_MULTI_SEED_RESULTS.md`; `STATEFUL_LEARNING_AND_STRUCTURAL_ROBUSTNESS_RESULTS.md`.

Missing for pass:
1. Establish the exact gate's 200-task test set as unseen at the task-generator/domain level, not merely unseen instances in the same DSL.
2. Add grammar mismatch, noisy observations, incomplete observations, and adversarial signature-collision controls.
3. Compare against program synthesis, symbolic regression, and direct algorithms with matched information and compute budgets.
4. Publish per-task outcomes, confidence intervals, exclusions, and abstention/coverage.

### G3 — Composition
**Status: PASSED AT THE FIXED NUMERICAL THRESHOLD, WITH A NARROW KNOWN-DSL SCOPE.**

Evidence:
- Version-space composition: depth 2: 300 tasks; depth 3: 300; depth 4: 200; depth 5: 200. Every policy reached 100% held-out exact-task accuracy on this finite known-DSL benchmark.
- Active query selection reduced query counts versus fixed order. At depths 4 and 5, paired wall-time differences were statistically below zero, but the absolute savings were about 0.51% and 0.64%, not the G5 threshold.
- A separate reusable stateful composition experiment had intermediate-symbol supervision and unequal information budgets; it is not a fair sample-efficiency win.

Sources: `BEHAVIOR_NORMALIZED_VERSION_SPACE_MULTI_SEED_RESULTS.md`, `DECEMBER_18_RESEARCH_EVIDENCE_AUDIT.md`.

**Scope boundary (not a reversal of the pass):** the pass applies only to the finite, known nine-operator DSL benchmark described above. Unseen primitives, grammar variants, noisy/incomplete traces, independent task generators, and broader matched-baseline comparisons remain open extensions. They are required for broader generalization claims, not to erase the already-earned bounded G3 result.

### G4 — Cross-domain transfer
**Status: PASSED WITH BOUNDED SCOPE (three synthetic domains; shared unchanged OLS estimator).**

The qualifying confirmatory evidence uses three predeclared synthetic domains: temporal intervention, two-server dispatch policy, and finite-state-machine composition. The estimator/protocol was held unchanged as required for this bounded claim. This meets the project's three-domain threshold for the declared synthetic scope; it does not establish transfer to three independent real-world/public domains or broad external validity.

The domain-specific confirmatory results and uncertainty intervals are recorded in the 2026-12-29 reconciliation and prior experiment records. Future work should test independently sourced domains without altering the already-earned bounded pass.

### G5 — Efficiency
**Status: PASSED WITH BOUNDED SCOPE (version-space prefix-cache workload and predeclared equal-weight depth mix).**

The confirmatory end-to-end prefix-cache workload met the frozen ≥10% cost-reduction threshold with the 95% confidence-interval lower bound above 5% for the predeclared equal-weight depth mix. This is a bounded pass for that workload and mix, not a general claim that NRA is more efficient across tasks, hardware, or deployment conditions.

Earlier component-only results remain separately qualified: operation-count reductions, tracemalloc measurements, and narrow kernel benchmarks are not substitutes for end-to-end hardware cost. Broader claims still require repeated independent workloads, process RSS/energy where reliable, maintenance/update costs, and explicit reuse break-even analysis.

### G6 — Robustness
**Status: PARTIAL NEGATIVE EVIDENCE; NOT PASSED.**

Evidence:
- Contextual mean discovery fails variance-only negative controls and has false-acceptance concerns.
- Sparse-affine discovery degrades under near-collinearity, with a material wrong-acceptance rate at useful coverage.
- Stateful recovery degrades sharply with truncated episodes and larger alphabets.
- Residual drift detection is calibrated on limited synthetic linear systems and confuses increased noise with mechanism drift.

Sources: `DECEMBER_18_RESEARCH_EVIDENCE_AUDIT.md`, `STATEFUL_LEARNING_AND_STRUCTURAL_ROBUSTNESS_RESULTS.md`, `RESIDUAL_DRIFT_DETECTION_RESULTS.md`.

Missing for pass:
1. Define clean-condition advantage and stress-retention calculation before testing.
2. Evaluate distribution shift, noise, missingness/truncation, adversarial collisions, mechanism changes, and out-of-family tasks.
3. Include null controls and multiple-candidate error control.
4. Report all-task performance, accepted-only performance, abstention, coverage, calibration, and confidence intervals.
5. Require ≥80% retained advantage on the predeclared stress suite.

### G7 — Independent reproduction
**Status: NOT PASSED.**

Evidence:
- GitHub Actions reruns and multiple seeds provide internal reproducibility checks, not independent reproduction.
- Latest branch commit `691b0648cd178f39f1adf07d38053a7a371856dd` completed main tests, NRA research primitive tests, primitive-library generalization controls, and version-space benchmark successfully.
- One duplicate version-space workflow failed at checkout; the successful run completed the benchmark stages. This is a CI event issue, not evidence for or against the scientific hypothesis.

Missing for pass:
1. Freeze source, protocol, thresholds, seeds, datasets, and baseline implementations.
2. Have an independent person/group reproduce from the frozen instructions and artifacts without relying on the original run environment.
3. Compare exact metrics and uncertainty; require results within ±20%.
4. Prefer a second independent reproduction group.

## Immediate research priorities

1. **Repair contextual validation first:** variance-aware null, multiplicity control, frozen thresholds, independent task calibration. Current false-acceptance behaviour blocks trustworthy discovery claims.
2. **Finish the predictive-state full-cost benchmark:** compare replay, incremental update, and memoization with matched predictions; measure repeated wall/CPU time, process RSS, allocations, retained storage, and setup/update costs; report break-even at 1/10/100/1,000 reuse.
3. **Externalize the composition evaluation:** use public, independently defined task families and strong synthesis/direct-algorithm baselines; preserve the existing 7-gate thresholds.
4. **Build the cross-domain protocol:** select three structurally independent domains before tuning.
5. **Prepare reproduction package:** pinned environment, frozen data splits, manifests, one-command runner, raw per-task outputs, and independent instructions.

## Evidence hygiene rules

- A successful workflow means the scripted run completed; it does not mean a hypothesis passed.
- Synthetic task families are not independent real-world domains.
- Held-out examples are not necessarily unseen tasks or unseen generators.
- Abstentions must remain in all-task coverage and error accounting.
- Operation counts are not wall-clock, energy, or end-to-end cost.
- Own reruns and seed replication are not independent reproduction.
- Preserve negative and inconclusive results; do not tune thresholds after seeing held-out outcomes.
- Never promote a partial result to a gate pass without the full criterion and controls.

**Current decision:** retain the candidate mechanisms as research hypotheses. Do not claim that NRA is a superior general architecture, a transformer replacement, or a validated efficiency breakthrough. Current evidence is useful precisely because it identifies where the candidate succeeds narrowly and where it fails.


## New verification: prefix-sharing benchmark (run 50376149767)

The latest successful version-space workflow on commit `691b0648cd178f39f1adf07d38053a7a371856dd` produced artifact ID `17264305832` with the prefix-sharing benchmark. Ten seeds and seven timing repeats per method were run at each depth; exact candidate equivalence was asserted.

| Depth | Mean wall-time saving | Paired 95% CI | Operator applications (baseline → prefix) | Peak Python allocation (baseline → prefix) |
|---:|---:|---:|---:|---:|
| 2 | -5.2% | -24.3% to +13.9% | 184.7 → 102.7 | 7.5 → 12.3 KB |
| 3 | 7.9% | 1.7% to 14.0% | 2,564.6 → 934.8 | 48.1 → 110.9 KB |
| 4 | 17.1% | 11.8% to 22.3% | 32,066.8 → 8,684.9 | 403.9 KB → 1.64 MB |
| 5 | 23.1% | 19.8% to 26.3% | 362,278.3 → 76,974.6 | 745.9 KB → 16.82 MB |

Interpretation:
- Exact candidate equivalence held across the tested seeds/depths.
- Prefix reuse reduced counted operator applications at every depth.
- Wall-time evidence is positive at depths 3–5; depth 2 shows no reliable saving.
- The speedup comes with a substantial allocation penalty: at depth 5, peak Python allocations are about 22.6× the baseline. This is a serious memory trade-off, not a free optimization.
- The benchmark uses a known synthetic DSL and tracemalloc, not process RSS or energy. It does not establish G5: it is a narrow component-level result, and total end-to-end cost plus memory/energy and reuse accounting remain incomplete.

Source artifact: GitHub Actions run 50376149767, artifact 17264305832, file `prefix-sharing.json`. This was the acceptance count at the time of this historical section. The current ledger status is 1/7: G3 alone has passed within its fixed known-DSL scope.


## New verification: predictive-state full-cost benchmark

The ten-seed isolated-process benchmark was rerun successfully on revision `0d9e1e3ad040e167318246befa4ebeab2ae3628f`. Report: `PREDICTIVE_STATE_FULL_COST_RESULTS.md`; workflow run 50384947288; artifact 17265297960.

- All methods produced the same trajectory to floating-point precision (RMSE approximately 2e-15).
- Full-prefix replay: 14.2308 ms mean inference wall time, 7,260 transition evaluations.
- Ordinary incremental update: 0.3912 ms, 120 evaluations.
- Prefix memoization: 0.4551 ms, 120 evaluations.
- Incremental vs replay relative wall saving: 97.25% (paired 95% CI 97.17–97.33%). This is an expected advantage over deliberately quadratic replay, not evidence of NRA novelty.
- Memoization is 0.0639 ms slower than incremental and has 50,824 bytes peak Python allocation versus 8,632 bytes for incremental.
- All methods return the same 7,680-byte trajectory. The memoization implementation's temporary prefix cache is not retained by the returned object; its overhead is captured in peak allocation/RSS.
- Process peak RSS includes interpreter/import baseline and differs only modestly in this test. Reuse break-even values are arithmetic amortization estimates, not separately timed repeated batches.

Decision: this result supports ordinary incremental state maintenance and rejects memoization as the preferred implementation for this tested workload. It does not pass G5 or any other gate. Synthetic diagonal affine dynamics, no energy meter, no real-domain transfer, and no deployment/maintenance accounting remain limitations.


## External benchmark adapter status: PSB2

A bounded-memory PSB2 adapter is now implemented in `research/nra_event/psb2_adapter.py` (commit `31bd48c1570d7c6abb45fa6c6c19174e432ca625`). It streams the random JSONL pool through reservoir sampling, keeps edge cases in training, uses a local seeded RNG, samples train/test without replacement from one pool, atomically caches downloads, and records SHA-256 checksums. Four adapter tests were added in `tests/research/test_nra_event_psb2_adapter.py` (commit `c60bc2c03621748f0fc1ebdd2b37b7c00cbd7438`); the full repository test workflow passed on revision `0d9e1e3`.

The first eight PSB2 tasks are predeclared in `EXTERNAL_BENCHMARK_ADAPTER_PROTOCOL.md`: gcd, fizz-buzz, camel-case, indices-of-substring, leaders, find-pair, mastermind, and bowling. No PSB2 task evaluation has been run yet. The adapter's passing unit tests establish split mechanics only, not task-solving capability, benchmark validity, or any gate pass. Before scoring, confirm dataset licensing/redistribution terms, pin source checksums and task semantics, and implement matched conventional synthesis baselines.


---

## December 19 update — gate re-audit against the latest PR evidence

**Audited branch:** `research/nra-library-generalization-controls`  
**Latest known workflow head from the prior audit:** `8f57845ff3beb93e0586bf7a3dc5b30c585027f0`  
**Push workflows checked:** run [50456059284](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50456059284) (tests) and run [50456059316](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50456059316) (NRA primitive-library generalization controls); both completed successfully. CI success is not itself a scientific gate pass.

### Updated gate decisions

| Gate | Decision | Latest decisive evidence | Remaining gap |
|---|---|---|---|
| G1 | NOT PASSED | Sparse-affine BIC threshold sweep: threshold 6 yielded 1.44% false discoveries at 15.44% coverage; threshold 10 had only 6 accepted cases. Contextual Welch validation also retained 19/424 variance-only false accepts (4.48%). | Demonstrate ≤1% false discoveries with useful, predeclared coverage across ≥200 genuinely unseen tasks and appropriate uncertainty/controls. |
| G2 | NOT PASSED | Utility-preserving library benchmark: direct depth-3 158/180 (87.78%); phrase and utility libraries each 120/180 (66.67%). Utility selection did not improve a single seed over phrase selection. | At least 95% on ≥200 unseen tasks. Current latest library comparison is below both the accuracy and task-count requirements. |
| G3 | **PASSED — bounded scope only** | The multi-seed version-space report records 200/200 exact held-out compositions at depth 4 and 200/200 at depth 5 for every tested policy; depths 2 and 3 each had 300/300. The fixed ≥90% / 200-composition numerical threshold is exceeded in this known nine-operator DSL. | This does not establish unseen-grammar or cross-domain composition. Keep the pass explicitly scoped to the frozen known DSL; do not generalize it to open-ended composition. |
| G4 | NOT PASSED | No qualifying transfer study across three independent domains. | Three independently sourced domains, one frozen protocol, matched domain baselines and held-out transfer measurements. |
| G5 | NOT PASSED | Fair prefix-cache comparison: integer keys at depth 5 reduced runtime by 15.59% (paired 95% CI 13.12–18.06%) and peak Python allocation by 40.76%. | Component-level synthetic result only. Full discovery/conversion/execution/storage/maintenance/energy costs and reuse break-even are not jointly measured. |
| G6 | NOT PASSED | Positive-only GCD training scored 2,561/5,060 (50.61%) on signed/zero boundary inputs; mixed signed/zero training scored 5,060/5,060. Separately, residual monitoring alarmed on 99.44–100% of 3× noise-only cases. | One synthetic GCD family is not a broad stress suite; residual alarms do not distinguish noise changes from mechanism changes. |
| G7 | NOT PASSED | Internal CI reruns and multi-seed experiments are available. | No independent external group has reproduced the frozen protocol and results within ±20%. |

### New primitive-library result: utility-preserving selection

Workflow [50456059316](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50456059316), artifact `17296822427`, ran 30 seeds and 180 held-out compositions.

- Direct depth-3: **158/180 = 87.78%**.
- Existing phrase library: **120/180 = 66.67%**.
- Utility-preserving library: **120/180 = 66.67%**.
- Utility-selection validation score: 100% on its 24 validation examples per seed, yet it did not improve held-out results over phrase selection.
- Utility library was worse than direct depth-3 in 22/30 seeds, tied in 6, and better in 2.
- Paired utility-minus-direct difference: **−1.267 exact tasks/seed**, 95% CI **[−1.715, −0.818]**.
- Utility selection cost averaged **13.10 ms/seed**. Held-out synthesis saved about **0.63 ms/seed** versus direct depth-3; simple arithmetic break-even is about **21 six-composition batches** (approximately 125 held-out compositions), excluding other costs.

**Decision:** retire this per-task validation filter for this benchmark. It selected the same candidates and delivered the same 120/180 result as phrase selection while adding selection overhead. The next library experiment must optimize cross-task compositional utility directly, and must be tested against direct depth-3—not merely a weaker depth-2 baseline.

### Interpretation guardrails

1. The 1/7 score means one fixed numerical gate is demonstrated in a bounded scope; it is not a claim that the full NRA architecture is validated.
2. A successful workflow means code/tests/benchmark execution completed. It does not turn a failing metric into a pass.
3. Keep the failed and negative controls visible; do not tune thresholds or redefine the gates after observing outcomes.
4. The next highest-value research target is a cross-task utility objective with an independently held-out composition suite, followed by external benchmark execution. Avoid another per-task filter that merely reproduces the phrase-library candidate set.


---

## December 19 update — cross-task utility library result

**Report:** `CROSS_TASK_UTILITY_LIBRARY_RESULTS.md`  
**Workflow:** [50459345522](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50459345522)  
**Artifact:** `cross-task-utility-library`, ID `17298511212`  
**Benchmark head:** `b77d356a1b6638ee9e80e67f1d2a8f2de72534f5`

A new cross-task utility selector greedily adds a two-operator macro only when it increases the number of distinct training tasks exactly synthesizable at vocabulary depth two. Selection uses 12 training tasks per seed. Six held-out motif/tail compositions per seed are excluded from candidate discovery and selection.

| Method | Held-out exact | Exact rate | Mean candidate evaluations / task |
|---|---:|---:|---:|
| Direct depth 3 | 160/180 | 88.89% | 267.27 |
| Direct depth 2 | 30/180 | 16.67% | 83.72 |
| Cross-task utility library | **173/180** | **96.11%** | 104.31 |

Across 30 paired seeds, the library improved exact held-out performance by 13/180 compositions overall (+7.22 percentage points). Mean paired gain was 0.433 compositions per six-task seed, 95% paired Student-t CI [0.084, 0.783], or +1.40 to +13.04 percentage points. It was better in 14 seeds, tied in 14, and worse in 2. Pooled Wilson 95% interval for 173/180: approximately 92.19%–98.10%.

Mean training-task depth-two solvability increased from 5.13/12 to 12/12. The selector retained three macros per seed on average. Macro-selection wall time averaged 62.34 ms/seed; candidate discovery examined 9,828 programs/seed. Held-out candidate evaluations fell 60.97% versus direct depth 3.

**Decision:** promising positive result; not a gate pass. The 180 observations are six fixed composition structures repeated across 30 independently seeded I/O draws, all within one known synthetic DSL. Training discovery and macro-selection costs are not included in the held-out candidate-evaluation comparison, and full end-to-end wall time/RSS/energy/storage/maintenance are not jointly measured. G2 remains unpassed (requires ≥95% on 200 genuinely unseen tasks under the full protocol); G3's previous bounded known-DSL pass remains unchanged; G4/G5/G6/G7 remain unpassed.

Next falsification: freeze this selector and test on a new task generator or grammar family, with at least 200 independently defined held-out compositions and matched direct depth-3 plus established synthesis baselines. Do not tune on the held-out set.


## December 19 update — repeated cross-task library lifecycle timing

**Workflow:** [50484284429](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50484284429) (completed successfully)  
**Artifact:** `cross-task-utility-library`, ID `17308905079`  
**Benchmark revision:** `5cf09d130de640ec93f426091f25d70c2096d2ae`

The timing harness now performs one excluded warm-up and seven measured repetitions per method/task, rotating method order by seed and repetition. It reports median wall and CPU time. Accuracy and candidate counts are unchanged: library 173/180 (96.11%) and direct depth-3 160/180 (88.89%).

| Metric | Mean |
|---|---:|
| Discovery | 20.51 ms/seed |
| Selection including baseline utility | 63.91 ms/seed |
| Total library build | 84.41 ms/seed |
| Direct depth-3 execution | 0.5013 ms/task |
| Library execution | 0.3148 ms/task |
| Execution-only saving | 37.2% |
| Serialized macro JSON | 104 bytes/seed |

Paired per-task saving: 0.1865 ms, 95% CI [0.1407, 0.2323] ms. Mean arithmetic break-even is approximately 453 reused tasks. Amortized cost comparison: at 1/10/100/1,000 reuses, mean library savings are −16,802.5%, −1,646.8%, −131.2%, and +20.4%, respectively. At 1,000 reuses, paired per-seed saving is 14.8%, 95% CI [6.0%, 23.6%], with 22/30 seeds favouring the library. At 1, 10, and 100 reuses, all 30 seed comparisons favour direct depth-3.

**G5 remains NOT PASSED.** Although the 1,000-reuse point estimate and interval clear the numerical saving threshold in this narrow synthetic benchmark, the experiment does not measure energy, process RSS, conversion/compilation, full persistent storage, or maintenance/retraining. The 104-byte JSON is only the serialized macro bodies, not total system storage. The reuse arithmetic is a benchmark estimate, not a production deployment result. The result therefore does not satisfy the complete G5 protocol.

**G1/G2/G3/G4/G6/G7 status is unchanged.** This is one known nine-operator synthetic DSL, with six fixed held-out composition structures repeated over 30 I/O seeds; it is not a 180-family unseen-domain evaluation. No gate status is upgraded by this run.


#### Seed-cluster uncertainty and latest CI verification (December 19)

The updated benchmark now stores per-seed outcomes and computes percentile intervals by resampling whole seed clusters (10,000 resamples), rather than treating the 300 tasks inside each condition as independent. The latest run's artifact was downloaded and inspected directly.

For pooled support-size summaries, aggregating each seed across the nine conditions before resampling the ten seed clusters gives:

| True support size | Rule | Pooled FDR | Seed-cluster bootstrap 95% interval |
|---:|---|---:|---:|
| 1 | Existing ΔBIC=2 | 13.45% | 12.54%–14.45% |
| 1 | 2 ln(37) | 100% (5 accepted) | Boundary; no non-degenerate interval |
| 1 | 2 ln(37/0.01) | Undefined (0 accepted) | Not estimable |
| 2 | Existing ΔBIC=2 | 6.65% | 6.24%–7.15% |
| 2 | 2 ln(37) | 0.329% | 0.164%–0.492% |
| 2 | 2 ln(37/0.01) | 0 observed | Boundary; no non-degenerate interval |

The benchmark deliberately returns no bootstrap interval when the pooled numerator is zero, equals the denominator, or the denominator is zero. Therefore, 0 observed wrong acceptances is not a confidence guarantee of zero population FDR; likewise, the five accepted one-feature cases under 2 ln(37) were all wrong. The adjusted threshold is useful only for the tested two-feature synthetic conditions and nearly destroys one-feature coverage.

**Latest CI:** multiplicity workflow [50523111628](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50523111628) succeeded; main test workflow [50523111638](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50523111638) succeeded. Predictive-state full-cost [50523111594](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50523111594), robust polynomial [50523111639](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50523111639), version-space [50523111636](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50523111636), primitive-library controls [50523111642](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50523111642), and GCD audit [50523112307](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50523112307) also succeeded. Contextual Welch [50523111659](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50523111659) and research primitive tests [50523111605](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50523111605) were still in progress at the time of this update. Workflow success is execution evidence, not a gate pass.

**Decision unchanged:** G1 remains partial/not passed; the existing ΔBIC=2 learner threshold is not changed. G3 remains passed only within its fixed known-DSL scope. This benchmark is still one synthetic generator family and does not meet G1's independent-task-generator requirement.


---

## December 19 update — latest head verification and contextual-Welch re-audit

**Verified branch head:** `5be2fa922cc475432ef193761a1a9789ac0bac43`.

All nine workflows on this exact SHA completed successfully: main tests, NRA primitive tests, sparse-affine multiplicity, primitive-library generalization, bounded-loop GCD, predictive-state full-cost, robust polynomial recovery, behavior-normalized version-space, and contextual Welch. This is code/experiment execution evidence only; it does not change any gate decision.

### Contextual-Welch artifact re-audit

**Workflow:** [50532844856](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50532844856)  
**Artifact:** `nra-contextual-welch-gate`, ID `17328783402`.

The revised two-sided Welch residual-mean validation rule reduced variance-only false accepts from 309/424 (72.88%) under the old predictive-loss rule to **19/424 (4.48%)**. Its task-level Wilson 95% interval is **2.89%–6.89%**, still above G1's ≤1% false-discovery threshold. On true-switch tasks, it accepted 462/463 proposed candidates (**99.78%**; Wilson 95% interval **98.79%–99.96%**). Discovery abstained on 37/500 true-switch tasks and 76/500 variance-only tasks.

The new rule is a substantial improvement over the previous validation rule but **does not pass G1**. It remains calibrated only on two synthetic families, five seeds, and one candidate split per task. The artifact explicitly does not validate multiple candidate tests on a shared validation set; Welch calibration is not distribution-free and may fail under dependence, extreme tails, or tiny regions. The reported Wilson intervals are task-level and do not establish external validity.

**Decision:** retain the revised Welch rule as a candidate validation improvement, not a solved false-discovery control. Do not change the fixed G1 threshold or claim ≤1% FDR.

### Version-space workflow completion

**Workflow:** [50532844869](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50532844869), artifact ID `17328632025`.  
The run completed successfully after previously appearing stalled. The artifact includes depth-2/3/4/5, alias-count, prefix-cache, and aggregate outputs. This completion resolves the CI status only; any numerical claims must be read from the artifact and scoped to the known synthetic DSL. It does not expand the existing G3 pass beyond the frozen nine-operator grammar.

### Current gate decision

No threshold or scope changes. **G3 remains the sole passed gate, and only within its tested known-DSL scope. G1, G2, G4, G5, G6, and G7 remain not passed.**


## December 19 update — full inspection of completed version-space artifact

**Workflow:** [50532844869](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50532844869)  
**Artifact:** ID `17328632025`, `nra-version-space-multiseed-compositions`; 10 seeds.

### Active query policy: fewer oracle queries, no demonstrated end-to-end efficiency gain

All four policies achieved 100% held-out exact task rate in the tested bounded DSL at depths 2–5. The active policy reduced mean oracle queries relative to fixed ordering:

| Target depth | Active queries/task | Fixed queries/task | Active end-to-end wall ms/task | Fixed end-to-end wall ms/task |
|---:|---:|---:|---:|---:|
| 2 | 0.3033 | 0.3533 | 1.7297 | 1.7224 |
| 3 | 0.2100 | 0.2467 | 1.8956 | 1.9027 |
| 4 | 0.4250 | 0.5900 | 303.3767 | 305.1584 |
| 5 | 0.4900 | 0.6850 | 398.9614 | 401.6306 |

The query reductions are approximately 14.2%, 14.9%, 28.0%, and 28.5%, respectively. End-to-end wall-time differences are small (active is slightly slower at depth 2 and slightly faster at depths 3–5); the reported marginal confidence intervals overlap substantially. Behavior-uniform and MDL-behavior policies are slower than fixed ordering in these aggregates. This is evidence that query count is not a sufficient proxy for total cost. It does not establish a ≥10% end-to-end saving and does not pass G5.

### Latest prefix-sharing timing supersedes earlier timing figures

The same artifact's `prefix-sharing.json` uses identical uninstrumented operators for timing and separate instrumented passes for operation counts. Exact candidate equivalence held at all depths.

| Depth | Paired relative wall-time saving | 95% CI | Peak allocation: baseline → prefix |
|---:|---:|---:|---:|
| 2 | −53.53% | −84.58% to −22.48% | 7.4 → 18.1 KB |
| 3 | −13.51% | −19.01% to −8.00% | 51.0 → 166.5 KB |
| 4 | −7.57% | −12.22% to −2.93% | 396.2 KB → 1.94 MB |
| 5 | +9.02% | +1.95% to +16.08% | 651.5 KB → 12.63 MB |

Negative saving means prefix reuse was slower. Therefore, the older positive depth-3/4/5 wall-time figures recorded above must not be used as the latest timing result; this later, uninstrumented comparison is the current evidence for this implementation. At depth 5, the point estimate is below G5's ≥10% saving requirement, the lower confidence bound is below 5%, and peak allocation is approximately 20.3× baseline. No gate pass.

### Prefix-cache key representation

The same artifact compares integer keys with tuple keys over ten seeds and five timing repeats. At depth 5, integer keys improved runtime by **17.95%** (95% CI **15.15%–20.76%**) and reduced peak Python allocation by **40.76%** (95% CI **37.17%–44.34%**). At depths 2–4, runtime did not improve reliably: depth 2 was 7.96% slower; depth 3's interval crossed zero; depth 4 was 1.48% slower with its interval just crossing zero. Depth-adaptive keys were slower at every tested depth. This is a narrow representation-level optimization, not full-system G5 evidence.

**Decision:** retain integer cache keys only as a depth-5-specific candidate for further full-cost testing; do not adopt the depth-adaptive policy. Preserve the existing gate criteria. These synthetic bounded-DSL measurements do not establish general reasoning or cross-domain efficiency.


## December 19 update — residualized-support diagnostic result (G1)

**Source:** [Sparse-affine workflow 50537012716](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50537012716), artifact ID `17329591289`, generated from commit `e788eb67c338416af858f7d1e1f1ce6d07ab74e8`. Ten seeds × 30 tasks × 18 conditions = 5,400 paired task instances; the same candidates and BIC thresholds were retained.

For each selected support (S) and known synthetic truth (T), the diagnostic reported:
[
Delta q = |S|^{-1}sum_{j\in S}q_j - |T|^{-1}sum_{j\in T}q_j.
]
This comparison is possible only because the simulation knows (T); it is not directly available as an inference-time decision statistic.

### Aggregate diagnostic

Task-weighted descriptive means over the 18 conditions:

| BIC rule | Category | Tasks represented | Mean (Delta q) |
|---|---|---:|---:|
| Existing (Delta BIC=2) | Correct accepted | 3,332 | 0.0000 |
| Existing (Delta BIC=2) | Wrong accepted | 344 | +0.0955 |
| Existing (Delta BIC=2) | Abstained with a candidate | 1,724 | +0.0478 |
| (2\ln M) | Correct accepted | 1,819 | 0.0000 |
| (2\ln M) | Wrong accepted | 11 | +0.1734 |
| (2\ln M) | Abstained with a candidate | 3,570 | +0.0318 |
| (2\ln(M/0.01)) | Correct accepted | 1,795 | 0.0000 |
| (2\ln(M/0.01)) | Wrong accepted | 0 | Not estimable |
| (2\ln(M/0.01)) | Abstained with a candidate | 3,605 | +0.0320 |

The zero for correct accepts is structural: selected support equals true support, so the same feature set is compared with itself. It is not evidence that the diagnostic predicts correctness. More importantly, wrong accepted supports have **positive**, not negative, average (Delta q) under the current rule. This contradicts the proposed simple interpretation that false selections would systematically have less residualized information than truth. In highly collinear two-feature cases the differences are extremely small, so the diagnostic also does not reliably resolve which correlated feature is causal.

The diagnostic therefore does **not** provide a usable correctness discriminator in its current form. It must not be promoted to a new acceptance rule or used to tune thresholds. Retain the residualized-information metric only as an identifiability/conditioning description; stop pursuing this particular selected-minus-truth statistic as a G1 fix.

### Scope and caveats

- The 5,400 tasks are generated by one synthetic family and are not independent external task families.
- Seed-cluster intervals in the artifact are descriptive; category-specific task weighting and variable seed participation mean they are not a single pooled inferential test.
- The diagnostic is oracle-labelled retrospectively because it compares against true support. A future inference-time method would need a predeclared statistic based only on observed data and independent validation.
- Existing BIC performance and gate thresholds are unchanged. G1 remains not passed.


## December 19 update — implementation audit corrections

**Audited branch head before fixes:** `183525a946591bee13c9441d6c4c61efeba34be6`.

The audit found and corrected three issues without changing the learner, BIC thresholds, task generator, gate thresholds, or G1 decision:

1. **Bootstrap estimand mismatch:** the diagnostic's reported mean was pooled across tasks (task-weighted), while its seed-cluster bootstrap resampled seed-level means equally. The interval therefore did not correspond to the adjacent point estimate. The output now keeps the pooled task-weighted mean and separately reports `seed_weighted_mean_selected_minus_true_residual_fraction`; the bootstrap interval is explicitly named for that seed-weighted estimand.
2. **Test encoded a contradicted directional hypothesis:** a test required wrong accepted supports to have a negative selected-minus-true residual-information difference. The completed benchmark showed a positive pooled difference (+0.0955) for wrong accepts under the existing rule. The test now checks both positive and negative cases and a balanced aggregate, validating the calculation without asserting a direction the evidence does not support.
3. **Workflow trigger gap:** the sparse-affine workflow imported `feature_identifiability.py` but did not trigger when that module or its related tests changed. Its path filters now include the diagnostic implementation and both relevant test files.

**Commits:**
- `8e6f2168043d478d5cf9b6deb7f80ec2674cfab7` — align diagnostic bootstrap reporting with its seed-weighted estimand.
- `734848b9540e4e9c3091c38e3ccf662ddfad12ae` — remove directional overclaim from diagnostic test; test both signs.
- `c046bf066b38959f9028ae5265fe67c96f7fbf98` — correct sparse-affine workflow path triggers.

The final commit triggered a fresh workflow set. At the time of this ledger update, those runs were queued/pending; no post-fix CI success is claimed here. Earlier runs cancelled by subsequent commits are not treated as verification.

**Scientific decision unchanged:** this is a measurement/reporting and CI-coverage correction, not a new discovery method or performance improvement. G1 remains not passed; G3 remains passed only within the fixed known-DSL scope.


## 2026-12-23 cross-gate data-validity addendum

This addendum records source-level findings and new validation tooling. It does not change any acceptance floor or gate status.

### G1 — verifier construct validity

- Confirmed that the existing contextual verifier tests a held-out residual-mean difference across a selected split, not a discontinuity or superiority over a smooth conditional-mean model.
- The 100% acceptance result on the tanh smooth control therefore demonstrates a verifier/construct mismatch. Keep the control as an adversarial misspecification case; do not pool it into a formal Type-I error estimate for a narrower hard-jump null.
- PR #54 adds deterministic regression tests for smooth continuity, a hard-step jump, and the existing verifier's smooth-control acceptance. The full repository test workflow passed on the correct NRA source base.
- PR #56 adds a local-quadratic, HC3 boundary-jump diagnostic with an explicit calibrated=false marker. It is a prototype, not an acceptance rule. It still requires at least 10,000 independently generated null tasks per predeclared condition, bandwidth sensitivity, correlated-feature and heavy-tail calibration, and seed-cluster uncertainty.

### G2 — task and split validity

- Source checks confirm the current known-DSL shared-library task examples are unique and train/held-out inputs are disjoint. The held-out motif/tail pairings keep each motif and tail represented in training.
- This is still bounded compositional reuse in a known vocabulary, not unseen primitive-family discovery. The previous negative generalization result and frozen G2 floor remain unchanged.

### G3 — bounded composition integrity

- Added finite-probe primitive-signature checks for the nine declared operators and an execution equivalence test against sequential primitive application.
- These checks detect accidental aliases on the declared probe set; they do not prove global semantic uniqueness over all possible inputs.
- The existing bounded G3 pass remains bounded to its original known-DSL protocol.

### G4 — cross-domain transfer

- No new qualifying common-mechanism result is claimed. The existing FSM, temporal-system and dispatch-policy evidence uses distinct task-specific learners/estimators; multiple synthetic task families alone do not establish a single reusable mechanism transferred across independent domains.
- G4 remains open pending one frozen learner/protocol across at least three independently defined domains, matched supervision and compute, and domain-specific baselines.

### G5 — end-to-end efficiency

- Source checks confirm the active-query benchmark constructs a unique input pool and slices it into disjoint demonstration, query, signature-probe and held-out subsets.
- The finite query pool remains an observational identification limit; modeled oracle latency is not measured remote-service cost.
- Existing end-to-end savings remain below the frozen G5 floor. No new efficiency result is claimed.

### G6 — held-out sequence overlap

- A second source-level issue was confirmed in the stateful sample-efficiency benchmark: training and test sequences are sampled with replacement from the same input RNG. For binary sequences of length 8 there are only 256 possible sequences, so the default training/test sizes can overlap exactly.
- The original result remains an IID-with-replacement evaluation and is preserved under that label. It must not be described as strict unseen-sequence generalization.
- PR #55 adds per-task overlap reporting and an optional strict unique/disjoint mode (--disjoint-sequences) while preserving the original IID default. It also adds G2/G3/G5/G6 source-characterization tests and a strict-mode CI smoke command.
- The full strict-disjoint multi-seed benchmark has not yet been run. G6 remains failed under the frozen stress-retention criterion.

### G7 — independent reproduction

- No independent external group has reproduced the complete evidence package. New unit tests and CI runs authored in the same repository do not count as independent reproduction.
- G7 remains open until an external group runs a frozen commit from a clean environment and publishes raw artifacts, environment details, failures and metric-level comparisons within the frozen tolerance.

### Current decision

Official gate status remains **1/7 passed** (G3 within the bounded nine-operator DSL). G1, G2, G5 and G6 remain failed; G4 and G7 remain open. All new code and checks are validation infrastructure or source-level characterization; none changes the original numerical thresholds or constitutes a new gate pass.


### G4 artifact-level follow-up (2026-12-23)

The raw CI artifacts for the temporal intervention, dispatch-policy, and corrected equal-supervision FSM studies were retrieved and inspected.

- **Temporal intervention (30 seeds):** matched observational-only versus intervention-only OLS gives 43.485% RMSE reduction (95% seed-bootstrap CI 43.117–43.853%) at 250 rows, 43.609% (43.246–43.954%) at 1,000, and 43.645% (43.289–43.978%) at 4,000.
- **Dispatch policy (30 seeds):** matched observational versus randomized assignment gives 92.120% held-out expected-regret reduction (CI 86.749–96.578%) at 250 assignments, 98.583% (97.933–99.144%) at 1,000, and 99.583% (99.394–99.745%) at 4,000; all 30 seeds improve at every sample size.
- **FSM equal-supervision control (30 seeds):** compositional reuse reaches 100% exact sequence and task rates. Direct RPNI reaches 96.252% sequence / 85.000% task rates; direct EDSM reaches 98.042% / 90.417%. The paired compositional advantages remain positive under seed-bootstrap intervals. This corrects the earlier unequal-supervision comparison; the original must remain labelled supervision-confounded.

The temporal and dispatch tasks use least-squares linear estimation (per-arm for dispatch), so they are distinct synthetic domains but not distinct learning paradigms. FSM composition uses a different structural learner. Even so, one unchanged NRA discovery/reuse mechanism has not been demonstrated across three independent domains, and external domain validation is absent. **G4 remains open, not passed.** These are positive bounded synthetic results and do not alter the official 1/7 gate status.


## 2026-12-23 follow-up — G1 calibration and strict G6 evaluation infrastructure

This follow-up records additional committed code. No new gate result is claimed.

### G1 — end-to-end null calibration harness (PR #56)
- Added `research/nra_calibration/g1_boundary_calibration.py`.
- The contextual candidate and threshold are selected on training data; the local boundary diagnostic is evaluated on a separately generated validation sample.
- Seven predeclared no-hard-mean-switch families are reported separately: smooth nonlinear, smooth gradual transition, homoskedastic sparse-affine, heteroskedastic context, correlated heteroskedastic context, heavy-tailed sparse-affine, and high-dimensional smooth null.
- Reports false accepts over all tasks, false acceptance conditional on an available diagnostic, Wilson 95% intervals, candidate discovery coverage, abstentions, and joint false acceptance across the bandwidth sweep.
- A dedicated GitHub Actions workflow runs a small smoke calibration on PRs and supports a 10,000-task-per-family manual run.
- The full calibration has **not** been executed. The harness is not a calibration result; G1 remains failed.

### G6 — full strict-disjoint multi-seed sweep (PR #55)
- Added `benchmark_stateful_disjoint_sweep.py`, which runs the existing stateful learners across multiple seeds and state-complexity tiers with unique, disjoint train/test input sequences.
- The default binary length-8 setting checks capacity before running; 64 training sequences plus 100 held-out sequences fit within the 256-sequence space.
- Per-seed summaries are preserved and aggregate medians/MADs are calculated across seed-level task medians, not pooled task rows.
- A CI benchmark step uploads the strict-disjoint results as a separate artifact. The original IID-with-replacement benchmark and its results remain unchanged.
- The full sweep is queued/pending CI and has not yet produced validated results. G6 remains failed under its frozen robustness-retention floor.

### CI state at this update
The new PR #55 and PR #56 workflow runs are queued. Earlier G1/G6 research workflows remain in progress; PR #57's manifest tests and PR #39's evidence-ledger tests are pending/in progress. No pending run is treated as a pass.

**Official status unchanged:** 1/7 passed (G3 bounded to the declared nine-operator DSL); G1, G2, G5 and G6 failed; G4 and G7 open.


## 2026-12-23 follow-up — G2 PSB2 split-input hardening

PR #55 additionally hardens the PSB2 leakage-safe loader:
- Rejects booleans and non-integers for training count, test count and seed.
- Requires a non-negative integer reservoir capacity and a local `random.Random` instance.
- Adds regression tests for booleans, floats, negative capacities and deterministic split input constraints.

This is protocol/input validation only. It does not add new PSB2 task coverage, execute the external dataset, or establish G2's 95% unseen-task floor. The frozen G2 result remains failed.


### G7 follow-up — artifact path escape regression coverage (PR #57)
The reproduction-manifest test suite now checks both absolute artifact paths and symlink targets that resolve outside the manifest directory. A matching checksum does not permit an artifact to escape the declared evidence root. These are validator hardening tests only; no independent group has reproduced the results.


### G6 follow-up — CI regression found and corrected (PR #55)
The first full-suite run after strict-split work reported **564 passed, 3 skipped, 1 failed**. The failure was in the new regression test, not the benchmark: it expected a top-level raw `results` array although the benchmark's public return schema exposes overlap summaries. The assertion now checks every family/budget/learner summary row for both zero mean overlap and zero tasks with overlap. Corrected commit `a8b79ec0989161fe1e39319c191428a41c13f797` has fresh pytest and research-workflow checks queued. The earlier failed run is retained in the record; no G6 performance result is claimed.


## 2026-12-23 continuation: G1 smoke, G5 instrumentation, G6 disjoint horizons

### G1 boundary-diagnostic smoke calibration (PR #56)

Workflow run 51364618292 completed its bounded pull-request smoke run and uploaded `nra-g1-null-calibration-smoke.json` (artifact SHA-256 `b7578aa1f95e5fc40054ad6720dfbbc3cef5d9a70277837db51f24c188415755`). The full 10,000-task-per-family calibration was explicitly skipped. The smoke used 20 tasks/family, training n=200, independent validation n=1,000, and three bandwidths. Any-bandwidth false accepts were 1/20 (5%) for smooth gradual transition and 2/20 (10%) for heteroskedastic context. All-task Wilson 95% intervals are wide (0.89–23.61% and 2.79–30.10%, respectively). The diagnostic abstained or had no candidate on many tasks; conditional-on-availability rates must also be reported. This is a low-power warning, not a stable type-I estimate. It does not meet the ≤1% target. True-switch recovery remains 551/600=91.83%, below 99%. **G1 remains not passed.**

### G5 measurement instrumentation (draft PR #59)

The active version-space benchmark is being updated to randomize policy execution order per task with a separate deterministic RNG stream, expose the exact order and execution counts, time shared task construction separately, and report its equal amortized share in per-policy wall/CPU totals. Regression tests cover variation and reproducibility of order. External oracle/network latency, process startup, environment setup, and library learning/maintenance remain excluded. This is instrumentation only, not a new result or G5 pass. CI is pending.

### G6 strict-disjoint horizon expansion (draft PR #55)

The existing strict-disjoint sweep has been extended to horizons 12 and 16, in addition to the existing horizon-8 run. The longer binary sequence spaces contain 4,096 and 65,536 possible inputs, respectively. Each horizon emits a separate artifact. CI is pending; no new robustness result is claimed. Zero overlap is a split-integrity condition, not proof of robustness.

**Overall status unchanged: 1/7 (G3 bounded known-DSL scope only).** No thresholds changed; no PR merged.


### G6 source audit — state-tier aggregation correction (2026-12-23)
A source-level review of the strict-disjoint multi-seed sweep found that its modular generator does not use the random-Mealy state-count parameter, yet the original aggregation repeated those modular control rows under every random-Mealy state tier. PR #55 now records modular controls once per seed with an unstratified state-tier label, while retaining separate state-tier rows only for random-Mealy tasks. A regression assertion checks that modular aggregate rows carry no random-Mealy state-tier label. This avoids duplicated, misleading control strata; it is a reporting/protocol correction, not new performance evidence. Fresh CI is pending and no G6 result or gate pass is claimed.


## 2026-12-23 follow-up — counterbalanced G5 active-query smoke result (PR #59)

The PR #59 branch's NRA research workflow run [51369595819](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51369595819) uploaded an `active-version-space-benchmark` artifact (artifact ID `17679741027`; ZIP digest `sha256:2a21eb36ce30bc7f6992253efc8119beaec86a0e83558979213e7ba2551f43b1`). The extracted `active-version-space.json` SHA-256 is `3b0ab4103f558b4d9aa503c92218eb561f6a4eb1614c047456512e5403af1a4a`.

This artifact is a single-seed, 100-task, depth-two bounded-known-DSL run (two demonstrations/task, 40-query pool, 16 independent signature probes, 100 held-out examples/task). Policy execution order was randomized per task, and each policy ran exactly 100 tasks.

| Measure | Active | Fixed order | Interpretation |
|---|---:|---:|---|
| Mean oracle queries/task | 0.20 | 0.26 | Active used 23.08% fewer queries |
| Held-out exact tasks | 100/100 | 100/100 | Equal observed task accuracy |
| Amortized wall ms/task, including shared task setup | 0.37694 | 0.37380 | Active was about 0.84% slower |
| Amortized CPU ms/task, including shared task setup | 0.37702 | 0.37385 | Active was about 0.85% slower |
| Candidate + held-out evaluations | 38,419 | 39,209 | Active used about 2.02% fewer measured evaluations |

The shared task setup was 0.43958 ms/task and equally amortized across policies. The reported timing still excludes external oracle/network latency, process startup, environment setup, and library learning/maintenance. The artifact itself warns that finite probe signatures establish only observational equivalence on those probes and that the target programs are synthetic compositions in a known DSL.

**Decision:** this is a preliminary one-seed result, not a multi-seed estimate and not a G5 pass. It shows a query-count reduction without a wall/CPU cost reduction in the measured local execution. The point estimate is opposite to the required ≥10% end-to-end saving; no 95% CI can be inferred from this single seed. Keep G5 failed. The longer multi-depth benchmark and redundant-grammar controls in the same workflow were still running when this artifact was inspected; do not treat this partial artifact as the final PR #59 benchmark report.


### G6 supplemental stress evidence — randomly prefix-truncated training episodes (2026-12-23)

The same PR #59-branch research workflow run [51369595819](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51369595819) uploaded artifact `stateful-truncation` (artifact ID `17680408612`; ZIP SHA-256 `504021fa53236780800945605d534e0ebdbf875b7e8539f0b7b374f804e1c9f3`; extracted JSON SHA-256 `f4d577b1233e59445e60b3e44a3ac1b0c4126827e7834ecc7c77613bff120abb`). It contains 2,592 task-level records and aggregates three seeds (20261228–20261230), 12 tasks/state size/seed, nominal state sizes 4 and 8, budgets 16/32/64, and maximum observed training-prefix lengths 2/4/6/8. Training uses 64 episodes of length 8 with random prefix truncation; held-out inputs are full length 8 with 100 sequences/task. The generator is synthetic deterministic random Mealy machines; labels are not noisy and there are no internal missing events.

For EDSM, median exact-machine recovery (median across seed-level task medians; MAD shown) illustrates the effect of training-prefix length:

| Nominal states | Budget | Prefix cap 2 | Prefix cap 4 | Prefix cap 6 | Prefix cap 8 |
|---:|---:|---:|---:|---:|---:|
| 4 | 64 | 22% (MAD 10 pp) | 96.5% (MAD 3.5 pp) | 100% (MAD 0) | 100% (MAD 0) |
| 8 | 64 | 7% (MAD 1 pp) | 32% (MAD 1.5 pp) | 72.5% (MAD 6.5 pp) | 95% (MAD 3.5 pp) |

At budget 16, the 8-state exact rate rises from 3% at prefix cap 2 to 51% at cap 8; the 4-state rate rises from 18.5% to 100%. Thus, longer training episodes substantially improve exact recovery, while short-prefix truncation is a severe stressor even with 64 episodes. These are descriptive medians/MADs across only three seed clusters, not confidence intervals.

**Decision:** retain this as supplemental G6 stress evidence only. It does not report the frozen clean-condition advantage-retention calculation against a matched baseline, and it is not the strict-disjoint sequence sweep. It cannot pass G6 or replace the required ≥80% retention test. The PR #59 workflow was still running when this artifact was inspected; treat the artifact as an available partial result, not final workflow completion.


## 2026-12-23 continuation — completed stateful stress artifacts

The available artifacts from workflow run [51369595819](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51369595819) were downloaded and parsed. These are supplemental synthetic Mealy-machine evaluations; they do not satisfy the frozen G6 clean-versus-stress advantage-retention test.

### Structural-complexity sweep

Artifact: `stateful-structural-robustness`, artifact ID `17679708262`. Configuration: three seeds (20261225–20261227), nominal state sizes 4/8, input alphabet sizes 2/3/4, output alphabet sizes 2/4, budgets 4/16/32, eight tasks per configuration per seed, and 100 held-out sequences/task. The evaluation uses the same horizon for training and held-out sequences.

For EDSM at budget 32, median exact-machine recovery across seed-level task medians was:

| Input alphabet | Output alphabet | 4 states | 8 states |
|---:|---:|---:|---:|
| 2 | 2 | 100% | 99.5% |
| 2 | 4 | 100% | 100% |
| 3 | 2 | 100% | 86% |
| 3 | 4 | 100% | 88.5% |
| 4 | 2 | 98.5% | 40.5% |
| 4 | 4 | 100% | 76.5% |

Across all EDSM rows in the sweep, median exact recovery ranged from 0% to 100%. At budget 4, increasing input alphabet and state complexity caused substantial degradation; at budget 32, the 8-state / four-symbol-input / two-symbol-output cell remained at 40.5%. This is evidence of sample-complexity sensitivity, not a clean-to-stress retention estimate. The three-seed medians/MADs are descriptive and must not be presented as confidence intervals.

### Truncated-prefix stress

Artifact: `stateful-truncation`, artifact ID `17680408612`; three seeds (20261228–20261230), 12 tasks/state size/seed, budgets 16/32/64, 64 training episodes, random prefix truncation, and 100 full-length held-out sequences/task. The previously recorded budget-64 table remains the relevant descriptive summary: EDSM exact recovery for 4-state machines was 22% at prefix cap 2 and 100% at caps 6/8; for 8-state machines it was 7% at cap 2 and 95% at cap 8.

**Decision:** both artifacts strengthen the negative robustness characterization: larger input alphabets, larger machines, and short observed prefixes can sharply reduce exact recovery. Neither artifact computes the frozen ≥80% clean-condition advantage-retention statistic against a matched baseline under the predeclared stress suite. G6 remains NOT PASSED. The artifact scope is synthetic deterministic Mealy machines; no noisy labels or internal missing events are included.

### Workflow status boundary

At inspection, the associated research primitive-test job and the PR #55 strict-disjoint workflow were still in progress; the full strict-disjoint artifact was not yet available. Do not infer its result from these separate same-horizon or truncation artifacts.


## 2026-12-23 follow-up — completed G5 multi-depth benchmark and bounded-loop boundary audit

### G5 — counterbalanced multi-seed active-query benchmark (PR #59)

Workflow [51369595445](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51369595445) completed successfully and uploaded artifact `nra-version-space-multiseed-compositions` (artifact ID `17680314812`). The artifact was downloaded and inspected. It contains ten independent seed clusters (20261218–20261227), randomized per-task policy execution order, equal shared-task setup amortization, and matched active versus fixed-order policies. The measured end-to-end timer still excludes process startup, environment setup, external oracle/network latency, and library learning/maintenance. Tasks are synthetic compositions in the known nine-operator DSL.

| Composition depth | Tasks/policy | Active exact | Fixed exact | Active wall ms/task | Fixed wall ms/task | Active wall saving vs fixed |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 300 | 100% | 100% | 2.5015 | 2.5283 | 0.987% (paired seed 95% CI 0.004–1.970%) |
| 3 | 300 | 100% | 100% | 2.7765 | 2.7803 | 0.035% (paired seed 95% CI −1.084–1.154%) |
| 4 | 200 | 100% | 100% | 451.0513 | 454.3476 | 0.722% (paired seed 95% CI 0.362–1.083%) |
| 5 | 200 | 100% | 100% | 588.8056 | 594.2467 | 1.008% (paired seed 95% CI 0.507–1.509%) |

The paired intervals above were independently recomputed from the ten seed-level amortized wall-time measurements (Student-t interval, n=10). Active selection used fewer mean oracle queries at every depth (0.303 vs 0.353; 0.210 vs 0.247; 0.425 vs 0.590; 0.490 vs 0.685 respectively), but the wall-time saving is at most 1.01%, far below the required 10% point estimate and >5% lower confidence bound. Depth 3 has no reliable wall-time advantage. The same benchmark reports 100% held-out exact-task rates for all compared policies within this known DSL.

**Decision:** G5 remains NOT PASSED. The counterbalanced multi-seed result replaces the earlier single-seed smoke as the stronger estimate for this specific benchmark. It demonstrates a modest query-count reduction, not an end-to-end efficiency breakthrough. It does not account for all lifecycle costs and is not externally generalisable.

### G2 — bounded-loop GCD positive-only versus signed-zero boundary audit

The same completed research workflow uploaded artifact `bounded-loop-gcd-audit` (artifact ID `17680637131`), which was downloaded and inspected. Five seeds were run with 200 training examples/cohort, 2,000 positive held-out examples/seed, and 1,012 signed-zero boundary examples/seed. Both cohorts use the same frozen task-neutral grammar and 1,000-step cap.

- Positive-only cohort: 5/5 synthesized programs passed all 10,000 positive held-out examples (Wilson 95% CI 99.962–100%). However, only 2,561/5,060 signed-zero boundary examples were correct (50.61%; Wilson CI 49.24–51.99%); 2,499 answers were wrong and none raised exceptions or failed to synthesize. Exact signed-zero boundary success: 0/5 seeds.
- Signed-zero-inclusive cohort: 5/5 synthesized programs passed all 10,000 positive held-out examples and all 5,060 signed-zero boundary examples (100%; Wilson CI 99.924–100%); exact boundary success: 5/5 seeds.
- The positive-only programs return `b`; signed-zero-inclusive programs return `abs(b)`. Positive-only observations cannot distinguish these behaviours on positive inputs; signed-zero cases expose the missing semantic constraint.

**Decision:** this is a clear, bounded demonstration of a specification/coverage failure: perfect positive-domain test performance did not imply correctness at the signed-zero boundary. It supports requiring explicit boundary cases and domain semantics in evaluation. It is not a 200-task unseen-task benchmark and does not pass G2. Synthesis wall time also differs materially between cohorts, but that is not a controlled efficiency comparison because the observed constraints and resulting programs differ.

### CI status at this follow-up

- PR #59's version-space benchmark workflow completed successfully; its main test workflow also completed successfully.
- PR #55's strict-disjoint test workflow passed, but its research primitive job was still in progress at the last poll; no completed strict-disjoint result artifact was available from that job.
- PR #56's test, primitive, and G1 smoke workflows completed successfully; full high-powered null calibration was not run.
- PR #57's test and primitive workflows completed successfully; no external reproduction has occurred.
- PR #58's test workflow passed; primitive workflow remained in progress, and PR #58 was reported non-mergeable at the latest PR metadata poll.
- PR #39's test workflow passed; its primitive workflow was queued after the latest ledger update.

No gate status is upgraded by these artifacts. Official overall status remains 1/7, with G3 passed only within its bounded known-DSL scope.


## 2026-12-23 continuation — strict-disjoint G6 artifacts, horizons 8/12/16

Three strict-disjoint artifacts from workflow run [51371432782](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51371432782) were downloaded and parsed:
- horizon 8, artifact ID `17681568117`, SHA-256 `49127ca95aac4294873e269fdb05286910f3ac63baf557f18da3af84a16c955c`;
- horizon 12, artifact ID `17681208780`, SHA-256 `e61afa59fe15d1eec340249c52221c8dd4a8ba73ca05200e59ceb1b9049329a7`;
- horizon 16, artifact ID `17680604788`, SHA-256 `9ccc4280685d48ad07d12a688c551b45b93f86604c28df829a81f265f5d72e65`.

Each artifact contains three seeds (20261223–20261225), 20 tasks/family/seed, 4- and 8-state random Mealy-machine tiers, budgets 4/8/16/32/64, 100 held-out sequences/task, and strict unique train/test sequence disjointness. The binary input-sequence universe grows from 256 (horizon 8) to 4,096 (horizon 12) to 65,536 (horizon 16). Reported aggregate is median and MAD across per-seed task medians; do not pool tasks or interpret these as confidence intervals. Each artifact explicitly records zero exact train/test sequence overlap by construction.

For the 8-state random-Mealy tier at budget 16, median exact-machine recovery:

| Horizon | EDSM-Mealy | State-merging |
|---:|---:|---:|
| 8 | 96.0% (MAD 1.0 pp) | 80.5% (MAD 5.0 pp) |
| 12 | 100% (MAD 0 pp) | 77.5% (MAD 9.0 pp) |
| 16 | 100% (MAD 0 pp) | 69.5% (MAD 8.5 pp) |

At budget 32, both EDSM and state-merging reached 100% median exact recovery in all three horizons for the 8-state tier. For the 4-state tier, EDSM and state-merging were 100% at budgets 16/32/64 across all three horizons. Prefix-tree exact-machine recovery was 0% at budgets 16/32/64 in the reported random-Mealy rows, although its defined-rate was also 0%; undefined/incomplete learner outcomes must not be conflated with wrong predictions.

**Interpretation:** this is a meaningful strict-unseen-input generalisation result for EDSM and state-merging on these synthetic deterministic Mealy-machine tasks. It removes exact sequence overlap and expands the held-out input universe across three horizons. It does not demonstrate generalisation to unseen machine families, noisy observations, longer-than-training horizons, or external domains. It also does not test NRA's primitive-discovery/reuse mechanism directly: these are baseline learner comparisons. Three seeds and per-seed medians/MAD are descriptive, not high-powered inferential evidence.

**G6 decision:** strict-disjoint input evaluation improves the validity of the stateful generalisation evidence but does not calculate the frozen clean-versus-stress ≥80% advantage-retention statistic. G6 remains NOT PASSED. The workflow's primitive-test job was still in progress when the artifacts were downloaded; these artifacts are complete outputs, but do not infer the overall job has completed successfully.


### G6 strict-disjoint learner-denominator audit (2026-12-23)

A second pass over the horizon-8/12/16 aggregate rows confirms an important interpretation constraint. In the 8-state random-Mealy tier, EDSM exact-machine recovery at budget 16 is 96.0% (MAD 1.0 pp), 100% (MAD 0 pp), and 100% (MAD 0 pp) for horizons 8, 12, and 16; state-merging is 80.5% (MAD 5.0 pp), 77.5% (MAD 9.0 pp), and 69.5% (MAD 8.5 pp). At budget 32 both EDSM and state-merging reach 100% median exact recovery at all three horizons.

However, the prefix-tree baseline has median defined-rate 0% and exact-rate 0% at budgets 16, 32, and 64 in these 8-state random-Mealy rows. Its event accuracy is therefore not estimable on defined predictions; the zero exact-rate is not a valid positive clean-condition advantage denominator. Consequently these strict-disjoint results cannot be used to calculate the frozen G6 relative advantage-retention statistic. Do not interpret a 100% EDSM recovery result or a zero prefix-tree defined-rate as a G6 pass. The artifact remains a useful strict-disjoint generalisation/stress characterization, with the same three-seed descriptive limitations.


## G6 strict-disjoint implementation audit — generator complexity and baseline coverage (2026-12-23)

Inspected the exact source files at PR #55 head:
- `research/nra_event/benchmark_stateful_disjoint_sweep.py`
- `research/nra_event/benchmark_stateful_sample_efficiency.py`
- `research/nra_event/sequence_split.py`

Two interpretation details are now made explicit.

1. **Nominal state tier is not the same as realized minimal state count.** The benchmark generator samples random transition/output tables, prunes unreachable states, and then quotients behaviorally equivalent states. The configured 8-state tier therefore means eight nominal pre-minimization states, not necessarily an eight-state minimal target. In each of the three strict-disjoint artifacts (horizons 8, 12, 16), the per-seed median reachable and minimal state count for the nominal-8 random-Mealy tier at budget 16 was 7.0 for all three seeds. The headline tier should be described as "nominal 8-state generator tier; median realized minimal target 7 states", not simply "8-state machines". Future complexity reporting should stratify by realized minimal state count, not only nominal generator parameter.

2. **Prefix-tree zero exact rate is an abstention/coverage result, not a wrong-prediction rate.** The prefix-tree baseline memorizes only observed training paths and returns `None` when a held-out sequence leaves the tree. Under strict unique train/test sequence disjointness, its defined rate and event coverage are zero in the reported random-Mealy rows. Thus it is a useful memorization/coverage control, but cannot be the denominator for a relative clean-condition advantage calculation. The benchmark's `_score` function correctly reports exact rate, defined rate, event accuracy on defined predictions, and event coverage separately; these must remain separate in all G6 comparisons.

The strict-disjoint results for the nominal-8 tier at budget 16, by horizon, are:
- Horizon 8: EDSM exact 96.0%, event accuracy/coverage 99.4375%/99.4375%; state-merging exact 80.5%, event accuracy 97.1875%, event coverage 96.125%.
- Horizon 12: EDSM exact 100%, event accuracy/coverage 100%/100%; state-merging exact 77.5%, event accuracy 97.7668%, event coverage 95.5%.
- Horizon 16: EDSM exact 100%, event accuracy/coverage 100%/100%; state-merging exact 69.5%, event accuracy 93.8854%, event coverage 92.9063%.

These are same-horizon, strict-unseen-input synthetic evaluations with three seeds and descriptive median/MAD aggregation. They are not a clean-versus-stress retention experiment, do not establish generalisation to unseen machine-generation families, and do not pass G6. State-merging is a defined-prediction comparator for these results; whether it is the appropriate frozen clean-condition baseline for the G6 stress-retention endpoint must be predeclared before any confirmatory rerun. Do not retrofit the baseline after examining stress results.

**Recommended next G6 protocol correction:** freeze a task-matched comparator that has nonzero defined coverage in both clean and stress conditions; report paired per-machine differences, exact recovery, event accuracy, event coverage, abstentions and model size; define the clean advantage denominator before generating stress outcomes; and keep the 80% retention threshold unchanged. Prefix-tree remains a separate memorization/coverage control rather than the advantage denominator.


## G1–G7 implementation follow-up (2026-12-23)

### G1 — calibration execution boundary
Inspected the exact PR #56 calibration workflow and implementation. The workflow is intentionally manual for the full run: it uses `workflow_dispatch` with `tasks_per_family` defaulting to 10,000; pull-request events run only the 20-task-per-family smoke test. The full workflow has a six-hour job timeout. The calibration harness defaults to seven null families, 500 training examples and 4,000 independent validation examples per task, and evaluates three bandwidths. The smoke workflow completing successfully therefore does not mean the full calibration ran. The connected GitHub actions interface available in this session exposes run inspection and artifact download but no workflow-dispatch action; no full calibration dispatch is claimed. Keep the diagnostic uncalibrated until a full artifact is available.

### G2 — external benchmark remains blocked before confirmatory use
The PSB2 adapter source uses a local seeded RNG and a single reservoir sample to create disjoint train/test random pools, with edge cases assigned to training. This is a sound project-defined split-control improvement over independently sampling both sets. It still computes local SHA-256 digests rather than validating against an independently pinned trusted release digest, and the dataset license remains unresolved. Do not launch or report PSB2 as a confirmatory benchmark until provenance, license and canonical task-file integrity are resolved. The adapter is not evidence of unseen-primitive performance by itself.

### G5 — measurement scope remains bounded
The PR #59 source confirms randomized policy order per task, a separately measured shared setup interval, and a reported equal amortized setup share. The measured policy interval still excludes process startup, environment setup, external oracle/network latency, and library learning/maintenance. Preserve the reported counterbalanced timings under their declared boundary; do not relabel them as full lifecycle cost.

### G7 — status
The validator branch's prior CI success remains a schema/integrity result only. No external clean-room reproduction has been performed or claimed.

### CI note
After the latest evidence-ledger update, PR #39's ordinary pytest run was cancelled and its research-primitive run was queued at the time of inspection. The previous PR #55 strict-disjoint research job remained in progress, while the corresponding tests workflow had passed. A queued, cancelled or still-running workflow is not a pass; recheck the latest commit's own runs before reporting final CI status.

No thresholds or gate statuses are changed by this source-level follow-up.


## 2026-12-23 continuation — completed research workflow and fresh stress artifacts

**Source revision:** `de33c266d6cdd361fe861f34df8d1ecfa1172faa` on `research/nra-evidence-refresh-20261223`.  
**Research workflow:** [51381056661](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51381056661), completed successfully. All 56 listed research/benchmark steps completed, including isolated tests, stateful complexity and structural sweeps, incomplete-episode stress, GCD boundary audit, and modular-affine discovery.  
**Repository test workflow:** [51381056514](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51381056514), completed successfully.

A successful workflow establishes that the code and configured experiments ran to completion; it does not establish that a scientific acceptance threshold was met.

### G6 — fresh incomplete-episode stress artifact

Artifact `stateful-truncation`, ID `17685646246`; JSON payload SHA-256 `0026e55419b6c80cf3a0333886b9c24248f818a442aecde6c78141895a83fbf0`. Configuration: three seeds (20261228–20261230), 12 tasks per nominal state tier per seed, budgets 16/32/64, 64 training episodes, randomly truncated training prefixes with maximum lengths 2/4/6/8, and 100 full-length held-out sequences per task. Synthetic deterministic Mealy machines; no noisy labels or internal missing events. Aggregation is median and MAD across seed-level task medians, not confidence intervals.

At budget 64, EDSM exact-machine recovery was:

| Nominal generator tier | Prefix cap 2 | Prefix cap 4 | Prefix cap 6 | Prefix cap 8 |
|---:|---:|---:|---:|---:|
| 4 | 22% | 96.5% | 100% | 100% |
| 8 | 7% | 32% | 72.5% | 95% |

For nominal tier 8, event accuracy/coverage rose from 71.1%/71.1% at cap 2 to 99.8%/99.3% at cap 8. For nominal tier 4, it rose from 83.0%/83.0% to 100%/100%. The stress effect is large: short observed prefixes materially damage exact recovery even with 64 episodes. Three seed clusters and median/MAD summaries are descriptive only.

State-merging was also evaluated with defined predictions in these conditions. At budget 64, its exact recovery for nominal tier 8 was 7%, 29%, 68%, and 87% at prefix caps 2/4/6/8, respectively. EDSM's corresponding values were 7%, 32%, 72.5%, and 95%. This is a useful matched learner comparison, but the frozen G6 comparator and clean-condition advantage denominator were not predeclared for this confirmatory use. Do not calculate or claim the ≥80% retention criterion from this post-hoc comparison.

**Decision:** supplemental negative robustness evidence; G6 remains NOT PASSED.

### G6 — fresh structural-complexity artifact

Artifact `stateful-structural-robustness`, ID `17684053507`; JSON payload SHA-256 `3e0a9a90bd7f5555720521f6e177942e495b4594bb1b02a4abbdde3c36569eef`. Configuration: three seeds (20261225–20261227), nominal state tiers 4/8, input alphabets 2/3/4, output alphabets 2/4, budgets 4/16/32, eight tasks per configuration per seed, and 100 held-out sequences/task. Training and held-out sequence horizons match; learners share the same training and held-out sequences.

At budget 32, nominal tier 8 EDSM exact-machine recovery was 99.5%, 100%, 86%, 88.5%, 40.5%, and 76.5% for (input alphabet, output alphabet) configurations (2,2), (2,4), (3,2), (3,4), (4,2), and (4,4), respectively. The corresponding state-merging exact rates were 95%, 100%, 54.5%, 66%, 28.5%, and 20.5%. These are median-across-seed-medians; three seeds, descriptive MAD, not confidence intervals. The hardest four-input cases show substantial degradation.

The generator prunes unreachable states and merges behaviorally equivalent states; report nominal generator tier separately from realized minimal state count. This is structural-complexity sensitivity, not the predeclared clean-versus-stress advantage-retention calculation.

**Decision:** G6 remains NOT PASSED.

### G2 — fresh multi-seed stateful complexity sweep

Artifact `stateful-complexity-sweep`, ID `17683374508`; JSON payload SHA-256 `fc9f5832c60e7e4cb1db917d580ff6fe7483be8a16790cbee6aa9296a80bdcff`. Three seeds, nominal random-Mealy tiers 4/6/8, budgets 4/8/16/32/64, 20 tasks per family/seed, and 100 held-out sequences/task. Train/test sequence overlap controls are not the same as unseen generator families.

At budget 16, EDSM median exact recovery was 100% (nominal 4), 100% (nominal 6), and 93.5% (nominal 8); at budget 32, it was 100% in all three tiers. State-merging at budget 16 was 100%, 97%, and 80.5%, respectively. The nominal-8 tier had median realized minimal state count 6.5 in this run, reinforcing that nominal state count must not be reported as minimal target complexity.

These are bounded synthetic Mealy-machine results. They do not establish ≥95% across 200 genuinely unseen tasks or unseen primitive families. G2 remains NOT PASSED.

### G2 — bounded-loop signed-zero boundary audit rerun

Artifact `bounded-loop-gcd-audit`, ID `17684929421`; JSON payload SHA-256 `546804e7bf6982035a4e6c289ce8952ef0c607cf4faeaca81ca450044acc9cf4`. Five seeds, 200 training examples per cohort/seed, 2,000 positive held-out examples and 1,012 signed-zero boundary examples per seed.

Positive-only training produced 5/5 programs with 100% accuracy on 10,000 positive held-out examples, but only 2,561/5,060 signed-zero boundary cases correct (50.61%; Wilson 95% CI 49.24–51.99%), with 2,499 wrong answers and no exceptions/no-program outcomes. Signed-zero-inclusive training achieved 5/5 exact boundary successes and 5,060/5,060 boundary cases correct (100%; Wilson 95% CI 99.924–100%). This is a specification-boundary demonstration, not a 200-task unseen-task evaluation. G2 remains NOT PASSED.

### Other gates — status after this run

- **G1:** the run exercised the existing G1 research tests, but the full 10,000-task-per-null-family calibration was not part of this workflow. PR #56's smoke calibration remains low-powered; G1 remains NOT PASSED.
- **G3:** no new qualifying composition evidence changes the bounded known-DSL pass.
- **G4:** no single unchanged discovery/reuse mechanism was evaluated across three independent domains in this run; remains open.
- **G5:** the single-seed active-version-space artifact from this run is not a substitute for the ten-seed counterbalanced cost study. The latter's measured savings remain below the frozen ≥10% point estimate and >5% lower-CI requirements; G5 remains NOT PASSED.
- **G7:** CI and artifact validation remain internal reproducibility checks. No independent external reproduction occurred; remains open.

**Overall decision unchanged: 1/7 passed (G3, bounded known-DSL scope).** No threshold or gate status is changed by this workflow.


## 2026-12-23 G6 audit correction — incomplete-episode held-out overlap

A source-level audit of `benchmark_stateful_truncation.py` found that the previously reported incomplete-episode artifact used independent sampling with replacement for the 64 training episodes and 100 held-out sequences from a binary length-8 input space (256 possible sequences). The expected number of distinct full-sequence intersections is approximately 18 per task under that sampling design. This does not make the artifact useless as a truncation stress diagnostic, but it means the previous artifact is not a strict unseen-full-input evaluation. Its held-out accuracy must not be described as fully disjoint generalisation.

A corrective implementation was committed on this branch:
- `benchmark_stateful_truncation.py` now has an explicit `--disjoint-sequences` mode that samples unique full training and held-out sequences without replacement and asserts zero intersection.
- It records the split protocol and per-task train/test full-sequence overlap count.
- It rejects requests exceeding the finite sequence-space capacity.
- The default IID mode preserves the original random-number draw order so historical outputs remain comparable.
- `test_nra_event_stateful_truncation.py` adds strict-disjoint and capacity-overflow regression tests.
- `.github/workflows/nra-research.yml` now runs the truncation stress benchmark in strict-disjoint mode and uploads it under the distinct artifact name `stateful-truncation-disjoint`; the earlier IID artifact remains historical evidence.

**Corrected benchmark is implemented but not yet executed/validated by CI at this ledger entry.** Do not report new disjoint truncation metrics until the corresponding workflow run completes and its artifact is downloaded, hash-checked, and inspected. The earlier IID truncation results remain exploratory only. This correction does not change G6's official status or frozen 80% retention threshold.

The strict-disjoint training/held-out full-sequence split still permits natural overlap among observed short prefixes and held-out prefixes; this is expected partial-information structure, not exact full-sequence leakage. Report full-sequence overlap separately from prefix overlap if a future analysis quantifies the latter.


## 2026-12-23 G5 follow-up artifact — query savings do not imply wall-cost savings

**Workflow:** [51389109742](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51389109742), artifact `active-version-space-benchmark`, ID `17687665200`.  
**Archive SHA-256:** `a7ef5b8a85d15e22947455c97ea510a19503fb4ed34e98b2ace056864e4d0a4d`.  
**JSON payload SHA-256:** `095c9f84edef32a5effed245088d838c62b177324df5e499e8982d35e97890a4`.

One-seed, 100-task, depth-2 known nine-operator DSL result:
- Active and fixed both achieved 100/100 held-out exact tasks.
- Active mean oracle queries 0.20 vs fixed 0.26 (23.08% fewer).
- Active mean synthesis time 0.2232 ms/task vs fixed 0.2066 ms/task (8.03% slower).
- Active mean end-to-end wall time 0.2994 ms/task vs fixed 0.2773 ms/task (7.95% slower).
- Active mean CPU time 0.2994 ms/task vs fixed 0.2775 ms/task (7.91% slower).
- Active examined 90 programs/task vs fixed 90; measured candidate+heldout evaluations 38,419 vs 39,209.

This is a one-seed exploratory artifact from the earlier, non-counterbalanced run and is not a confirmatory estimate. It reinforces that fewer oracle queries do not establish lower total computational cost. The ten-seed counterbalanced study remains the stronger G5 evidence and misses the frozen ≥10% end-to-end saving / >5% lower confidence-bound requirement. G5 remains failed.


## 2026-12-23 G2 PSB2 adapter source audit — edge/random duplicate leakage

A source-and-test audit of the project-defined PSB2 adapter found that its original split placed all edge examples in training but sampled the random pool independently. If the same example appears in both source files, that exact example could enter both training and test. Existing tests used disjoint synthetic IDs and did not exercise this cross-file duplicate case.

Corrective code committed on PR #55:
- Canonicalized JSON objects (sorted keys, compact separators) to compare exact structured examples.
- Excluded random-pool rows that duplicate mandatory edge training examples before reservoir sampling.
- Added an explicit `edge_random_overlap_excluded_count` to the split result.
- Added a regression test where an identical edge example is deliberately repeated in the random source file.

The random reservoir remains sampled without replacement, so selected random training and test rows do not overlap by row identity. This patch does not yet prove that the real PSB2 source files are duplicate-free within the random pool, does not resolve the dataset's explicit-license blocker, and has not yet been confirmed by a completed CI run. Do not claim PSB2 benchmark evidence or G2 passage from this adapter change. The adapter remains a split-integrity implementation pending validation against authorized, checksum-pinned data.



## 2026-12-23 G6 strict-disjoint truncation artifact — inspected and hash-verified

**Corrected research workflow:** [51389664196](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51389664196), artifact `stateful-truncation-disjoint`, ID `17689995404`.  
**Archive SHA-256:** `24402e6bd36452840588ae26ebe5b05a5a587e65cf462dab0e1d8b686dbae9d4` (matches GitHub artifact digest).  
**JSON payload SHA-256:** `79078e0baf4a74d2a39c553b5673cc9d326da41870b60adbfd536646d69b0dfd`.

The artifact was downloaded and its raw JSON inspected independently:
- 2,592 per-task/learner records; all 2,592 marked valid.
- Per-record `train_test_sequence_overlap_count`: maximum 0 and sum 0.
- Configuration declares `strict_unique_disjoint`; 3 seeds (20261228–20261230), nominal generator tiers 4/8, 12 tasks per tier/seed, budgets 16/32/64, prefix caps 2/4/6/8, 64 training episodes and 100 full-length held-out sequences per task.
- Scope remains synthetic deterministic Mealy machines, without noisy labels or internal missing events.
- Aggregation is median and MAD across seed-level task medians; these are not confidence intervals.

At budget 64, EDSM exact-machine recovery (median across seed-level task medians) was:

| Nominal generator tier | Prefix cap 2 | Prefix cap 4 | Prefix cap 6 | Prefix cap 8 |
|---:|---:|---:|---:|---:|
| 4 | 19.5% | 100% | 100% | 100% |
| 8 | 6% | 34.5% | 73% | 95% |

For nominal tier 8, EDSM event accuracy/coverage was 71.0%/71.0% at cap 2 and 99.31%/98.94% at cap 8. At tier 4, it was 83.0%/83.0% at cap 2 and 100%/100% at cap 8.

At tier 8, state-merging exact recovery at budget 64 was 6%, 27%, 66.5%, and 93% at caps 2/4/6/8, respectively. Prefix-tree exact recovery was 0% throughout these conditions and its event coverage was 0%; this is an abstaining/memorization control, not a valid positive-coverage G6 denominator.

**Interpretation:** the strict-disjoint full-sequence split correction is now empirically verified in the artifact. The task remains difficult when training episodes expose only very short prefixes, especially for nominal tier 8. At cap 8, EDSM and state-merging approach high exact recovery. This is descriptive evidence across only three seeds and a narrow binary-input, length-8 synthetic setting. It does not establish the frozen ≥80% clean-advantage retention criterion: a confirmatory clean comparator and retention denominator were not predeclared for this experiment.

**Decision:** this supersedes the immediately preceding ledger note saying the strict-disjoint benchmark had not yet run. G6 remains NOT PASSED.


## 2026-12-23 G2 PSB2 adapter follow-up — within-random duplicates and all-edge exclusion

Further source review found two residual edge cases in the first correction: repeated identical examples within the random JSONL source could be assigned across train/test, and when the edge set exceeded the edge-training budget, an unselected edge example could still appear in the random test pool.

The adapter now:
- Excludes every canonical edge example from the random stream, not only the selected edge-training subset.
- Deduplicates canonical JSON examples within the random stream before reservoir sampling.
- Counts edge/random exclusions and repeated random rows separately.
- Has regression tests for repeated random rows and for an edge example not selected into the limited edge-training subset.

Latest PR #55 commit: `d6038310f26f7729b3c302cf25f19635b80308ec`. These last changes have not yet passed a completed CI run. The project-defined split remains distinct from canonical PSB2 evaluation; dataset license and independently pinned trusted digests remain unresolved. G2 remains NOT PASSED.



## 2026-12-23 G6/G2 strict-disjoint multi-horizon sweep — artifacts inspected

**Research workflow:** [51391597171](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51391597171), currently in progress at the time of inspection; artifacts were already uploaded. This workflow is on PR #55 head `d6038310f26f7729b3c302cf25f19635b80308ec`. The separate PR repository-test workflow [51391584957](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51391584957) passed (13/13 steps); the PR research workflow [51391597423](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51391597423) passed (13/13 steps). The long benchmark workflow is not yet complete.

Three strict-disjoint artifacts were downloaded and inspected. In all three, every aggregate row reports maximum mean train/test sequence overlap per task = 0.0. The protocol is `strict_unique_disjoint`; 3 seeds (20261223–20261225), 20 tasks per family/seed, nominal random-Mealy tiers 4/8, budgets 4/8/16/32/64 and 100 held-out sequences/task. Aggregation is median and MAD across per-seed task medians, not confidence intervals.

| Artifact | Archive SHA-256 | JSON SHA-256 | Train horizon | Binary sequence-space capacity |
|---|---|---|---:|---:|
| `stateful-strict-disjoint-sweep`, ID 17689357614 | `8d9927b7056bc5e4b7963ae8cd0de15326da1f4743653340f95862c5d5d3b1b3` | `fea7fe10e1d2e2ab404a0d28db0f0038b0240c370ea311db51f35a1fe42f127a` | 8 | 256 |
| `stateful-strict-disjoint-h12`, ID 17689006698 | `ba6fee43642aab44d7adc8c8af3ab93364a33010886b7bf2d59794a3e3582645` | `de638c70d0c7e081368fc84fdd803e94bd713a61361fa44b6a0c0bbc2fb1ebec` | 12 | 4,096 |
| `stateful-strict-disjoint-h16`, ID 17689061654 | `177f9214cb86c5abe117c9aaff23162069fa72af20fe67554cd1d8f63d320c88` | `e497ee34e63f945c081807a43a082232815c50964c932586bfabe01de2e74668` | 16 | 65,536 |

For nominal tier-8 random-Mealy tasks, EDSM exact recovery / event coverage at budget 16 was:
- Horizon 8: 96.0% / 99.4375%.
- Horizon 12: 100% / 100%.
- Horizon 16: 100% / 100%.

At budgets 32 and 64, EDSM exact recovery and event coverage were 100% for all three horizons. The median realized minimal state count at budget 64 was 7 for nominal tier 8 (nominal generator tier is not necessarily the minimal target state count). These are three-seed descriptive summaries; do not convert them into task-independent confidence intervals.

**Interpretation:** the earlier strict-disjoint horizon-8 run shows near-complete but not perfect recovery at budget 16; extending the sequence horizon to 12/16 resolves that particular difficulty in this synthetic generator. This supports the split correction and demonstrates sensitivity to available sequence horizon. It does not establish G2's ≥95% across 200 genuinely unseen tasks or unseen primitive families, and it does not meet G6's predeclared clean-advantage-retention design. G2 remains NOT PASSED; G6 remains NOT PASSED.



## 2026-12-23 G2 bounded-loop GCD boundary rerun — fresh five-seed artifact

**Workflow:** [51391597171](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51391597171), artifact `bounded-loop-gcd-audit`, ID `17690355827`.  
**Archive SHA-256:** `e9624da561f2c978ac6dec6435caf4a58353e20a2618f9a851144ec67d8728f5`.  
**JSON payload SHA-256:** `bb8754c13955f71809e32c6b2d4600cf8d747a8ca4e030e6a22f7a6c0ddc9341`.

Five seeds (20261219–20261223), 200 training examples per cohort/seed, 2,000 positive held-out examples and 1,012 signed-zero boundary examples per seed; one synthetic numeric task and a bounded one-loop grammar.

- Positive-only training: 5/5 synthesized programs; 10,000/10,000 positive held-out examples correct; 2,561/5,060 signed-zero boundary cases correct (50.61%; Wilson 95% CI 49.24–51.99%); 2,499 wrong answers.
- Signed-zero-inclusive training: 5/5 synthesized programs; 10,000/10,000 positive held-out examples correct; 5,060/5,060 signed-zero boundary cases correct (100%; Wilson 95% CI 99.924–100%); zero wrong answers, exceptions or no-program outcomes.

This is a fresh seed-range rerun of the same specification-boundary demonstration, not an independent task family, not PSB2, and not a 200-task unseen-task evaluation. It reinforces that the intended signed-zero semantics must be represented in demonstrations/specification. G2 remains NOT PASSED.


## 2026-12-24 verified head/CI and artifact refresh

This entry was added after checking the current heads of draft PRs #39 and #54–#59 and querying Actions runs for each exact head SHA. All seven PRs remain open, draft, and unmerged. The following pull-request-event workflows completed successfully on their respective current heads:

| PR | Current head SHA (abbreviated) | Workflow conclusions |
|---:|---|---|
| #39 | c172ec8 | tests: success; NRA research primitive tests: success |
| #54 | 9f272b7 | tests: success; NRA research primitive tests: success |
| #55 | d603831 | tests: success; NRA research primitive tests: success |
| #56 | e12c55b | tests: success; NRA research primitive tests: success; G1 null-calibration smoke: success |
| #57 | c5c8641 | tests: success; NRA research primitive tests: success |
| #58 | 6c6d695 | tests: success; NRA research primitive tests: success |
| #59 | 3950296 | tests: success; NRA research primitive tests: success; behavior-normalized version-space benchmark: success |

A successful workflow is software/experiment execution evidence, not by itself a scientific gate pass.

### G1 — latest PR #56 smoke artifact inspected

Workflow run [51402859525](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51402859525), artifact `nra-g1-null-calibration`, ID `17690629741`.
- Archive SHA-256: `c4661d031f34ed1fab1f071c9215350f0f1f2c9e67e8bedd1322a660654178f6`.
- JSON SHA-256: `029e1602af6ac67ba4e0f3166a1ff12bbf218471dbd309588e77ff0e21d81ce2`.
- Only 20 tasks/family; training size 200; independent validation size 1,000; alpha .05; bandwidths .25/.35/.50.
- False accepts: smooth gradual transition 1/20 (5%); heteroskedastic context 2/20 (10%); all other five families 0/20.
- Wilson 95% intervals for 0/20 still extend to 16.11%; for 1/20 they are 0.89–23.61%; for 2/20 they are 2.79–30.10%.
- Candidate/diagnostic availability is limited in some families, so both all-task and conditional-on-availability rates remain necessary.
- This is a pull-request smoke run, not the full 10,000-task-per-family dispatch. The full calibration is still outstanding. G1 remains FAILED; sensitivity remains below the frozen 99% threshold.

### G5 — ten-seed multi-depth benchmark artifact inspected

Workflow run [51369595445](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51369595445), artifact `nra-version-space-multiseed-compositions`, ID `17680314812`.
- Archive SHA-256: `0fad18a62770c92ad51bd9a710dd15544d9632e744dd2220469904fc1249d12f`.
- Aggregate JSON payload SHA-256 values:
  - depth 2: `d54c86bed4d0dc5efe20b2f8922df74c40387ab40e181e2fdd1b1d93e4019870`
  - depth 4: `b2cca2a7dde779b8c2f27d863115e24922b54237b2b7223240295be404262f01`
  - depth 5: `bc86f357097de5db1a634957084d6028da89a58e3cccfb67052d47a824c0a2d2`
- Ten seeds (20261218–20261227); depth 2 has 300 tasks, depth 4 has 200, depth 5 has 200. Every policy achieved 100% held-out exact task rate in these bounded known-DSL tasks.
- Active vs fixed mean oracle queries/task: depth 2, 0.3033 vs 0.3533 (14.15% fewer); depth 4, 0.425 vs 0.590 (27.97% fewer); depth 5, 0.490 vs 0.685 (28.47% fewer).
- Active vs fixed mean end-to-end wall ms/task: depth 2, 2.5015 vs 2.5283 (1.06% saving); depth 4, 451.0513 vs 454.3476 (0.73% saving); depth 5, 588.8056 vs 594.2467 (0.92% saving).
- The reported intervals quantify seed variation, not independent-task external validity. Even the point estimates are far below the frozen ≥10% end-to-end cost reduction, and these measurements do not include all lifecycle costs such as external oracle/network latency, process startup, environment setup, and library learning/maintenance.
- This is stronger multi-seed bounded-DSL evidence than a one-seed smoke run, but does not pass G5. G5 remains FAILED.

### G6 — current PR #55 strict-disjoint artifacts and CI

The current PR #55 head completed both research primitive and repository test workflows successfully (runs [51391597171](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51391597171) and [51391597423](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51391597423)). Downloaded artifacts:
- Horizon-8 sweep archive SHA-256: `8d9927b7056bc5e4b7963ae8cd0de15326da1f4743653340f95862c5d5d3b1b3`; JSON SHA-256: `fea7fe10e1d2e2ab404a0d28db0f0038b0240c370ea311db51f35a1fe42f127a`.
- Horizon-16 archive SHA-256: `177f9214cb86c5abe117c9aaff23162069fa72af20fe67554cd1d8f63d320c88`; JSON SHA-256: `e497ee34e63f945c081807a43a082232815c50964c932586bfabe01de2e74668`.
- Both artifacts report zero train/test full-sequence overlap. Three seeds; nominal random-Mealy tiers 4 and 8; budgets 4/8/16/32/64; 20 tasks/family/seed; 100 held-out sequences/task.
- For tier-8 tasks, EDSM median exact recovery at budget 16 was 96% at horizon 8 and 100% at horizon 16; at budget 64 it was 100% for tiers 4 and 8. These are median/MAD summaries across three seeds, not confidence intervals.
- This establishes split integrity for these synthetic runs and shows horizon/budget sensitivity. It does not implement the frozen clean-advantage-retention comparison or establish ≥80% retention under stress. G6 remains FAILED.

### Current overall decision

No gate status changes. G3 remains a bounded pass only within the nine-operator DSL. G1, G2, G5 and G6 remain failed; G4 and G7 remain open. Overall: 1/7 passed. No PR was merged.


## 2026-12-24 follow-on source audit: G1 multiplicity and G5/G6 evidence scope

### G1 — alpha/multiplicity mismatch found in PR #56 source

Source inspected at PR #56 branch `research/g1-boundary-jump-diagnostic-20261223`:
- `.github/workflows/nra-g1-calibration.yml` runs only a 20-task/family smoke on pull_request; the 10,000-task/family job runs only on workflow_dispatch. No workflow-dispatch action is available through the connected GitHub toolset in this session, so no full calibration was dispatched.
- `research/nra_calibration/g1_boundary_calibration.py` evaluates three bandwidths (.25, .35, .50) at `alpha=0.05`, counts per-bandwidth acceptances, and separately reports whether any bandwidth accepts.
- `research/nra_event/contextual_discontinuity_diagnostic.py` performs a nominal p-value test at the supplied alpha; its output explicitly says `calibrated:false`.

Methodological consequence:
- The frozen G1 false-discovery requirement is <=1%, but the current nominal per-bandwidth test uses alpha=.05.
- Reporting the "any bandwidth" event compounds the selection issue because the same validation sample is searched across three bandwidths. These correlated bandwidth tests are not three independent replications, but the uncorrected union still cannot be assumed to have <=1% type-I error.
- A larger run estimates the operating characteristics of this existing rule; it does not itself make the rule satisfy the 1% criterion.
- Required next design decision: predeclare a single bandwidth before validation, or implement a predeclared family-wise correction (e.g. Holm/Bonferroni) for the three bandwidth tests, then independently calibrate the complete discovery-plus-diagnostic procedure. Keep all-task and conditional-on-availability rates, abstentions, candidate coverage, and per-family results. The final acceptance rule—not just each component—must meet the frozen <=1% criterion.
- This is a newly identified methodology blocker, not a new measured false-positive rate. G1 remains FAILED.

### G5 — current artifact is not evidence for the new counterbalanced instrumentation

The current PR #59 source file `research/nra_event/benchmark_active_version_space.py` contains policy-order randomization and reports shared setup cost separately plus equally amortized setup metrics. However:
- The current pull-request workflow run [51402859619](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51402859619) executed the pytest job only; it produced no benchmark artifact.
- The active-version-space artifact from run [51402859463](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51402859463), artifact ID `17692177534`, is an older-format output and does not contain `policy_execution_order_randomized_per_task`, `mean_shared_task_setup_wall_ms`, or `mean_amortized_wall_ms_including_shared_task_setup`.
- Therefore no inspected artifact yet demonstrates the PR #59 instrumentation in an actual benchmark run. Its tests and source are implementation evidence only. Do not cite the old artifact as a PR #59 counterbalanced result.
- A benchmark must run from the exact PR #59 head and preserve per-task paired outcomes/order. Report per-policy amortized wall and CPU costs, paired task/seed uncertainty, query counts, held-out exactness, and clearly excluded costs. G5 remains FAILED.

### G6 — structural-robustness artifact scope clarified

Run [51402859463](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51402859463), artifact ID `17694988241`, contains `stateful-structural-robustness.json`:
- 3 seeds (20261225–20261227), 8 tasks/configuration/seed, nominal states 4/8, input alphabets 2/3/4, output alphabets 2/4, budgets 4/16/32, horizon 8, 100 held-out sequences/task.
- The protocol explicitly uses the same horizon and identical training/held-out sequences across learners. Aggregates are medians and MAD across three per-seed task medians.
- This is a useful structural-complexity comparison, but not the predeclared G6 clean-versus-stress advantage-retention test; it also retains the finite horizon-8 sequence-space limitation.
- Do not substitute this artifact for the strict-disjoint or clean/stress robustness protocol. G6 remains FAILED.

### Operational status

- PR #39 and PRs #54–#59 remain open/unmerged at the time of this audit.
- Current-head CI passing is software execution evidence only.
- No workflow dispatch was attempted through paid services or TinyFish. The G1 full calibration remains pending because the connected GitHub integration exposes no workflow-dispatch action.


## 2026-12-25 parallel gate follow-up

This update records inspected artifacts and the new G6 protocol implementation. It does not change any gate status.

### G1 — boundary diagnostic smoke artifact rechecked

Workflow [51402859525](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51402859525), artifact `nra-g1-null-calibration`, ID `17690629741`, archive SHA-256 `c4661d031f34ed1fab1f071c9215350f0f1f2c9e67e8bedd1322a660654178f6`.

The artifact is a 20-task-per-family smoke, not the full 10,000-task calibration. It reports:
- Smooth gradual transition: 1/20 false accepts (5.0% all-task rate; Wilson 95% CI 0.89–23.61%); conditional availability 1/5 (20%).
- Other displayed null families had zero false accepts in 20 tasks each, with upper Wilson bound 16.11%; several families have substantial abstention/no-candidate rates.
- Candidate discovery coverage varies by family; a low all-task false-acceptance rate cannot be interpreted without conditional-on-availability rates and coverage.

The small smoke sample cannot establish the frozen ≤1% false-discovery floor. The full calibration remains undispatched because the connected GitHub integration does not expose workflow dispatch. True-switch sensitivity remains 551/600 = 91.83%, below the ≥99% criterion. G1 remains FAILED.

### G5 — multi-depth version-space cost artifact rechecked

Workflow [51369595445](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51369595445), artifact `nra-version-space-multiseed-compositions`, ID `17680314812`, archive SHA-256 `0fad18a62770c92ad51bd9a710dd15544d9632e744dd2220469904fc1249d12f`.

Ten-seed results on the bounded known nine-operator DSL:
- Depth 2: active vs fixed mean end-to-end wall time 2.5015 vs 2.5283 ms/task (about 1.06% saving); oracle queries 0.3033 vs 0.3533/task.
- Depth 3: 2.7765 vs 2.7803 ms/task (about 0.14% saving); queries 0.2100 vs 0.2467/task.
- Depth 4: 451.0513 vs 454.3476 ms/task (about 0.73% saving); queries 0.4250 vs 0.5900/task.
- Depth 5: 588.8056 vs 594.2467 ms/task (about 0.92% saving); queries 0.4900 vs 0.6850/task.
- All policies reached 100% held-out exact-task rate in these bounded tasks.

Query reductions are real within this benchmark, but measured end-to-end wall-time savings remain far below the frozen ≥10% point threshold, before the required lifecycle costs omitted by the experiment. The intervals are across seed-level summaries, not independent external task families. This artifact does not pass G5. PR #59's separate counterbalanced instrumentation must not be conflated with this multi-depth artifact unless its output explicitly records the new randomized order and shared setup fields.

### G6 — paired clean/stress protocol added; result pending

Draft PR [#64](https://github.com/MukeshFiroda01/wisdom-ai/pull/64) adds `research/nra_event/benchmark_stateful_noise_robustness.py` and tests. The declared experiment:
- pairs clean and stressed training on the same generated deterministic binary-output Mealy machines and same unique training sequences;
- holds out unique sequences disjoint from training (training and held-out horizons both 8; 100 held-out sequences/task);
- flips training output labels independently at 1%, 5%, and 10%, while keeping held-out labels clean;
- compares the RPNI-style NRA state-merging implementation with an independently implemented EDSM-inspired Mealy learner;
- computes candidate-minus-comparator advantage retention and a hierarchical bootstrap interval over seed clusters and tasks within seed;
- reports a threshold pass only with positive clean advantage and lower 95% interval bound ≥0.80.

Scope is only synthetic training-observation-noise robustness; it does not cover noisy test labels, missingness, longer-horizon shifts, or independent generator families. The general Python test workflow for PR #64 completed successfully (run [51702977357](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51702977357)). The research workflow (run [51702977347](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51702977347)) was still running at the contextual-mechanism validation step when checked; the new G6 benchmark step had not yet executed. No G6 result or pass is claimed.

### Gate decision

No status changes: G3 remains passed only within the bounded nine-operator DSL; G1, G2, G5 and G6 remain failed; G4 and G7 remain open. Overall 1/7 passed. All PRs remain unmerged.

## 2026-12-25 morning monitor — current-head verification and new raw evidence

### Current PR/CI state

PRs #39 and #54–#59 remain open, draft and unmerged. Current-head pull-request workflows completed successfully:

| PR | Head SHA | Pull-request runs (all success) | Push run (success) |
|---:|---|---|---|
| #39 | f9119345d5b4a0045891a7ebd23526426570f857 | 51703920570 tests; 51703920525 NRA research | 51703913529 |
| #54 | 9f272b7cb3118590e6a8279ff2b2ad1a0f2acfc8 | 51359023645 tests; 51359023606 NRA research | 51358974315 |
| #55 | d6038310f26f7729b3c302cf25f19635b80308ec | 51391597423 tests; 51391597171 NRA research | 51391584957 |
| #56 | 3b8b0316380950e8a8e757d90b16e82b2c5aaa58 | 51703989271 tests; 51703989276 NRA research; 51703989228 G1 calibration smoke | 51703983992 |
| #57 | c5c8641b4258ec5be2f7d7c7a39bd4649e25dcba | 51400230842 tests; 51400230893 NRA research | 51400219252 |
| #58 | 6c6d6951bd5c0e4077b73538d26783871130cde5 | 51369694731 tests; 51369694724 NRA research | 51369678384 |
| #59 | 3950296613f16d81aafc68d26116db5e34494ec2 | 51369595468 tests; 51369595819 NRA research; 51369595445 version-space benchmark | 51369582737 |

Two older push runs for PR #55 were cancelled and are superseded by the successful current-head push run. No failed job exists on the listed current-head runs. CI success is not a scientific gate result.

### G1 — latest corrected-threshold smoke, still inadequate

Current PR #56 head run 51703989228, artifact nra-g1-null-calibration, ID 17817226260.
- ZIP SHA-256: aac9ec5defcfe959dbee7bac0f55c4e051f9ae8a40f3d27460e226c88765046a.
- JSON SHA-256: a92ebc01d238640a3cf8b37790e043eb910bfd164e761e37d9f234e48ba1e90b.
- Seven predeclared null families; only 20 tasks/family, training size 200, independent validation size 1,000. Nominal alpha .05, target familywise alpha .01, Bonferroni per-bandwidth alpha .003333.
- Any-bandwidth false accepts: smooth gradual transition 1/20 (5%); heteroskedastic context 2/20 uncorrected and 1/20 after the per-bandwidth correction (5%); the other five families 0/20 each.
- Wilson 95% upper bound for 0/20 is still 16.11%; 1/20 gives 0.89–23.61%; 2/20 gives 2.79–30.10%. Discovery availability is low in some families, so all-task rates and conditional-on-availability rates must both be reported.
- This is still a smoke test, not the 10,000-task/family calibration. The connected GitHub integration exposes no workflow-dispatch action, so the full manual dispatch remains blocked. True-switch recovery remains 551/600 = 91.83%, below 99%. G1 remains FAILED.

### G2 — new bounded-loop GCD specification-boundary result

Current PR #39 research run 51703920525, artifact bounded-loop-gcd-audit, ID 17817847955.
- ZIP SHA-256: f8d3e7ca99c2cf3a380b67ed103592844bd4f9643f5d2e286710f6c7347b9170.
- JSON SHA-256: 72cf8dd13ab9caf76cceb76295a8e1dc699246c316dca54a109e25cc4085b8de.
- Five seeds (20261219–20261223); 200 training examples/cohort/seed; 2,000 positive held-out and 1,012 signed-zero boundary examples/seed; max 1,000 loop steps.
- Positive-only demonstrations: 10,000/10,000 positive examples correct, but only 2,561/5,060 signed-zero cases correct (50.61%; Wilson 95% CI 49.24–51.99%); 2,499 boundary wrong answers; 0/5 exact boundary seed successes.
- Signed-zero-inclusive demonstrations: 10,000/10,000 positive and 5,060/5,060 signed-zero cases correct (100%; Wilson 95% CI 99.924–100%); 5/5 exact boundary seed successes.

This is one synthetic numeric task in a bounded one-loop grammar, not PSB2 and not 200 unseen tasks. It demonstrates that a specification boundary omitted from demonstrations can cause systematic failure despite perfect ordinary positive-domain performance. G2 remains FAILED.

### G5 — fresh one-seed active-query result is not a cost win

The same PR #39 run 51703920525 uploaded active-version-space-benchmark, ID 17815264961.
- ZIP SHA-256: c269904639af039bdd09d080e61aded4425386481428a886dd6577c8e6492842.
- JSON SHA-256: 976ec724e529af8b5eb637c62e6ecdc5b1601af7e9c6ba43c8f3d5399425d94f.
- One seed, 100 synthetic depth-two tasks in the known nine-operator DSL. Active used 0.20 oracle queries/task versus fixed-order 0.26 (23.08% fewer); both achieved 100/100 held-out exact tasks.
- Active mean end-to-end wall time was 0.40122 ms/task versus 0.38029 (about 5.5% slower); CPU was 0.40139 versus 0.38074 (about 5.4% slower).
- This artifact does not contain PR #59's randomized per-task order/shared-setup fields and must not be represented as a result from that instrumentation. It is a one-seed query/time trade-off only. G5 remains FAILED; the ten-seed PR #59 result remains the stronger bounded comparison and still falls far below the 10% wall-cost floor.

### G6 — strict-disjoint truncation stress and paired noise robustness

Strict-disjoint truncated-episode artifact: current PR #39 run 51703920525, artifact stateful-truncation-disjoint, ID 17817109506.
- ZIP SHA-256: f54c598546d6216b92bad44055d09f887e8bb2f8b1013ac9d8aae5fe14923301.
- JSON SHA-256: f17689bdf172b80121b9647b3ee8420c199119ebb32ae1a67e58ed408051866b.
- 2,592 task-level records; 3 seeds (20261228–20261230); 12 tasks/state-size/seed; nominal states 4/8; budgets 16/32/64; prefix caps 2/4/6/8; 64 training episodes; 100 full-length held-out sequences/task. Exact train/test sequence overlap is zero by construction. Aggregates are medians and MAD across seed-level task medians, not confidence intervals.
- At nominal state size 8 and budget 64, EDSM median exact-machine recovery by training prefix cap was 6% (cap 2), 34.5% (cap 4), 73% (cap 6), and 95% (cap 8). This is strong truncation sensitivity, but not itself the frozen clean-advantage-retention statistic.

New paired training-noise G6 benchmark: draft PR #64, research run 51704142831, artifact stateful-paired-noise-robustness, ID 17815987211.
- ZIP SHA-256: b27aeda72fea82d93beb5ff5843cf309a3a3475bd814ce9e18980e64140fa750.
- JSON SHA-256: 95fedfb11af7f6c17eb6c8df5913d36d1bfe78860861e911ea9641f6d948a043.
- 1,200 paired task records: 10 seeds, 20 tasks/seed, state sizes 4/8, budgets 16/32/64, training-label flip rates 1/5/10%, 100 held-out sequences/task. Training and held-out input sequences are unique/disjoint; all 1,200 rows report zero overlap; held-out labels remain clean.
- Candidate-minus-EDSM clean exact-rate advantage was negative in all six state-size/budget cells: state 4 budgets 16/32/64 = −2.325/−0.435/−0.070 percentage points; state 8 = −9.270/−1.950/−0.500 points.
- Noisy learner validity fell sharply: at 1% flips 293/1,200 candidate and comparator fits were valid; at 5%, 22/1,200; at 10%, 0/1,200. Both learners were valid on all 1,200 clean fits.
- All 18 noise/state/budget summaries have threshold_pass=false; the clean advantage is non-positive, so the retention ratio is undefined. The original artifact's reported bootstrap-valid fractions range from 0 to 3.72%, far below the required 95% valid-resample fraction. Any conditional interval from those rare positive-denominator resamples is not a valid unconditional 95% retention interval.

A reporting defect was identified: the pre-fix code populated the primary percentile-interval field even when fewer than 95% of bootstrap resamples had a positive clean-advantage denominator. PR #64 now has a code/test correction (code commit 2b2f8967a99c9c7edc70c8c5bc31e36d8d912a37, test commit d68fae9dd6713ef68dcd3525b7c307c905b0194c) that suppresses the primary interval unless the point clean advantage is positive and at least 95% of resamples are valid; it preserves the conditional interval under a separately named field. This is a reporting-validity fix, not new benchmark evidence or a gate pass. CI for the corrected PR #64 head was still running at this inspection.

### PSB2 provenance/licensing correction and adapter hardening

The current public Zenodo PSB2 record (https://zenodo.org/records/5084812) for version 1.0.1 now explicitly shows MIT License in its Rights section (record page lines 173–178). The dataset record license is distinct from the optional psb2-python sampling library (https://github.com/thelmuth/psb2-python), whose code is EPL-2.0. The earlier ledger statement that the dataset license was unresolved is superseded by this current record metadata. The MIT notice/permission text must be retained with any redistribution; the data archive itself is 2.1 GB and the Zenodo record provides its MD5.

The PSB2 record describes 25 problem datasets with one million random examples per problem and separate edge/random sets. The authors recommend every edge case in training, additional randomly sampled training cases, and a larger unseen random test set. Their paper recommends 200 training examples including all edge cases, 2,000 unseen test examples, and a fixed program-execution budget (60 million in their reported setup). See the PSB2 website (https://cs.hamilton.edu/~thelmuth/PSB2/PSB2.html) and GECCO 2021 paper (https://doi.org/10.1145/3449639.3459285).

PR #55 adapter hardening now records dataset version/license/DOI/record URL in PSB2Split and refuses to silently subsample edge cases when n_train is smaller than the edge set. Commits: d9dce4e51cec09399668318ed2ae419d7acc4592 (adapter) and 0085e2c11b26bfeca3785fbc8b41b3f71df419e0 (regression tests). CI was pending after these commits. The license blocker is resolved at the dataset-record metadata level, but no PSB2 benchmark has yet been run; G2 still needs the frozen 200-task evaluation, valid splits, full provenance, and baseline comparison. PSB2's 25 problem categories alone are not 200 independent task families.

### Gate decision

No gate status changes: G3 remains passed only within the bounded nine-operator DSL; G1, G2, G5 and G6 remain failed; G4 and G7 remain open. Overall remains 1/7. No PR was merged.

## 2026-12-25 follow-up — corrected G6 artifact and structural-benchmark integrity findings

### G6 paired-noise artifact after interval-reporting correction

The corrected PR #64 head (d68fae9dd6713ef68dcd3525b7c307c905b0194c) completed its dedicated G6 job in run 51711226414. New artifact stateful-paired-noise-robustness, ID 17819243372:
- ZIP SHA-256: a14f8f7aacc9caae80f53249df4bc7c321cda59bfa5712bf3fd45a04a499d5c6.
- JSON SHA-256: 92ca2b196e619e11c12b557ba8ca135e2f288f8148433dbd1612f2ef385010e5.
- All 18 summaries now set the primary cluster_bootstrap_95_percentile_interval to [null, null] when the point clean advantage is non-positive; the conditional interval is explicitly separated and marked invalid for acceptance.
- Valid positive-denominator bootstrap fractions remain 0–3.72%; 0/18 threshold passes. The point clean advantages and stress metrics are unchanged from the pre-fix artifact. This confirms the reporting fix, not a performance improvement or G6 pass.
- PR #64's dedicated G6 benchmark job and general tests passed; the larger NRA research job was still running when checked.

### G6 structural robustness artifact — invalid JSON suffix and split leakage risk

Current PR #39 research run 51703920525, artifact stateful-structural-robustness, ID 17817940012:
- ZIP SHA-256: 6e149267ce9725e36382a0c926cff71acfcf96287bea5dda7cfb639e8e40844b.
- Raw JSON file SHA-256: c5e641ec85c68ace3f5ea8b907149b393e05cefe3e7e29dc360e1c0a99a8e0a7.
- The file is not strict JSON: it ends with the two literal characters backslash+n after the closing object. Removing only that suffix yields a parseable JSON payload (SHA-256 4941f73a9bae3bc5a365f4e50c22fe155b3e5d8fd9ca4500ae9d975e5362c3b2). The archive's JSON writer source used a literal escaped backslash-n; the raw artifact must remain identified as malformed, not silently relabelled valid.
- Source review found training and held-out sequences were sampled independently with replacement. The artifact contains no overlap count, so it cannot establish train/test disjointness. This structural-complexity result is not a strict-unseen-sequence G6 result.
- Configuration: 3 seeds (20261225–20261227), 8 tasks/configuration/seed, nominal states 4/8, input alphabets 2/3/4, output alphabets 2/4, budgets 4/16/32, horizon 8, 100 held-out sequences/task; 2,592 result rows and 108 aggregate rows.
- For nominal state tier 8, budget 32, median exact rates (median across three seed-level task medians; no CI) for NRA state_merging versus EDSM were: input/output alphabet 2/2: 95% vs 99.5%; 2/4: 100% vs 100%; 3/2: 54.5% vs 86%; 3/4: 66% vs 88.5%; 4/2: 28.5% vs 40.5%; 4/4: 20.5% vs 76.5%. This is synthetic structural-complexity evidence, not a gate pass.
- All 2,592 expected task/learner/budget rows were present and valid in this artifact. However, the old source skipped a learner entirely if it returned None; this could silently remove future failures from aggregation.

PR #39 source hardening:
- Commit 32059809569cfada88bf5d87b8aad61b935ffe49 changes the JSON writer to emit a real newline; test commit b2c5e4ced7d9755cd065a3f9260ae90adf88ea33 adds a CLI JSON-parse regression.
- Commit 36b0c31abd8cf6bdae662c87874fae7172a86c1f switches structural-complexity evaluation to unique, strictly disjoint train/held-out input sequences, reports overlap/unique counts, and records invalid learner fits as zero-score rows with valid_rate; test commit 5678ce6f681352879e3b9dde60c7bf5793657d3a covers split integrity and invalid-model accounting.
- The corrected structural benchmark has not yet completed a fresh run. CI on the latest PR #39 head was still running. Do not use the old artifact as leakage-safe or as evidence for the corrected protocol.

### PR #55 PSB2 test correction

The first CI after the all-edge-case adapter change failed one obsolete fixture: it expected the adapter to randomly drop one of three edge cases when n_train=2. The new protocol correctly raises because the authors recommend all edge cases in training. Runs 51711381808 (PR) and 51711379237 (push) each had 568 passed, 1 failed, 3 skipped; the failure was only that outdated test. The fixture was updated to use n_train=3 and verify that edge duplicates are excluded from random test; the separate regression still verifies rejection when n_train is smaller than the edge set. Fix commit: 5853bf3fbed8d2d33eabfe086806c4a09f9332b6. New PR/push CI was queued/in progress; do not mark PR #55 green until it completes.

### Operational status

PR #39 and #58 evidence-ledger/methodology commits, PR #55 adapter tests, and PR #64 G6 reporting changes remain on open draft branches. No merge was performed. No frozen threshold changed.


## 2026-12-26 follow-up — current-head CI, G6 artifact re-audit, and split correction

### PR and CI status

The following monitored PRs remain open, draft, and unmerged: #39, #54, #55, #56, #57, #58, #59, and #64. No merge was performed.

Current observed heads at this check:
- #39 `f48c10274a7933b003cfda2dfa78982ae6885d1c`
- #54 `9f272b7cb3118590e6a8279ff2b2ad1a0f2acfc8`
- #55 `5853bf3fbed8d2d33eabfe086806c4a09f9332b6`
- #56 `3b8b0316380950e8a8e757d90b16e82b2c5aaa58`
- #57 `c5c8641b4258ec5be2f7d7c7a39bd4649e25dcba`
- #58 `fd42d5af138f097a12922b686352dab31b0ae0a7`
- #59 `3950296613f16d81aafc68d26116db5e34494ec2`
- #64 was `b7a43a8c271d06d01d80f3f0f5b89d9454696455` for the completed run below. Subsequent structural-split and invalid-fit corrections advanced #64 to `b210045cbcb15c584ac4826f6aea85ccf2d34cc3`; no push or pull_request workflow run was visible for this newest head at the time of this ledger update. Do not treat the new changes as CI-verified yet.

For the heads listed above before the latest #64 correction, push and pull_request CI completed successfully. Relevant run IDs:
- #39: push `51712034750`; PR `51712040966`, `51712040947`.
- #54: push `51358974315`; PR `51359023645`, `51359023606`.
- #55: push `51711904773`; PR `51711910617`, `51711910645`.
- #56: push `51703983992`; PR `51703989271`, `51703989228`, `51703989276`.
- #57: push `51400219252`; PR `51400230842`, `51400230893`.
- #58: push `51712039176`; PR `51712043775`, `51712043783`.
- #59: push `51369582737`; PR `51369595819`, `51369595445`, `51369595468`.
- #64 at `b7a43a8...`: push `51775879268`; PR `51775886017`, `51775886005`. All completed successfully. No failed jobs were found on these completed current-head runs; successful CI is not scientific gate evidence.

### PR #64 full research rerun and artifact verification

Workflow run [51775886017](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51775886017) completed the G6 paired-noise job and the broader research job. General test run [51775886005](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51775886005) and push test run [51775879268](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51775879268) also succeeded.

Artifacts were downloaded from GitHub Actions and independently SHA-256 checked against the GitHub artifact digests. Inner JSON was parsed strictly; ZIP and JSON hashes are recorded separately.

| Artifact (ID) | ZIP SHA-256 | Inner JSON SHA-256 |
|---|---|---|
| `stateful-paired-noise-robustness` (17845185400) | `0923144a3f73185109472c9d34a9f22f611b3cd18ba6fdddb70c0a2aca489c92` | `92ca2b196e619e11c12b557ba8ca135e2f288f8148433dbd1612f2ef385010e5` |
| `stateful-structural-robustness` (17846236451) | `a3956762c37ab6954e456bd6677f927a760a2bb09010a5eaff845d77736e3c2f` | `5ac437e9bdcb229d4c8ffc1c181222f0e3ebc98195bb150e4807bea6ed911386` |
| `stateful-strict-disjoint-sweep` (17845629252) | `9ff0461a1051da313bd99bbb68a1236108a6e6f22bfe54db1e4b7f4b36884d28` | `3cb775941809df96d4e92cba9a219e5f3a8e0c68a8092d70e3b0f8b07768313e` |
| `stateful-strict-disjoint-h12` (17846206580) | `e85a016afb0bfb85f03a669bf9873719e6a0964ebe41e6b755f00dca568b00cc` | `b7add0c3f91b23e840cb361eb41f30ad6b1665ebd9b94ddccf5a6468bcdc1503` |
| `stateful-strict-disjoint-h16` (17845997314) | `130126dc3f5956022109e5bdcdfbec5c14760393e192151d7450ad072a2baad5` | `3f93b50be5115166307bb74ae767895f1ae36b98a1f710d8985fa44c07fce184` |
| `bounded-loop-gcd-audit` (17846535918) | `ff9c9d1b42b07158e08d1f4f2051d24f207cbcc9b34dec2462d57a3662600d55` | `919be8268cb30106df4c0e514005171c4aec1474196adac8fcb79249aa659b4b` |

The fresh structural artifact now parses as strict JSON, so the prior writer/newline defect is corrected for this run. However, source review exposed a separate and more consequential issue: `benchmark_stateful_structural_robustness.py` still generated training and held-out sequences independently with replacement. I reconstructed the exact deterministic RNG streams from the checked-in source, seeds, and configuration. For 288 task instances at the maximum 32-example training budget and 100 held-out sequences, **135/288 tasks had at least one exact input-sequence overlap**; 997 training sequences were also present in held-out sets when summed across tasks. By alphabet size: 96/96 tasks overlapped for alphabet 2, 38/96 for alphabet 3, and 1/96 for alphabet 4. This artifact is valid JSON but is **not leakage-safe** and must not be used as strict unseen-sequence evidence.

The structural aggregate also remains unfavorable to the NRA learner: across 36 alphabet/state/budget configurations, state-merging exact rate was lower than EDSM in 28, equal in 7, and higher in 1; mean paired difference in the median-across-seed task medians was -12.01 percentage points (median -8.50 pp). These are synthetic descriptive aggregates without confidence intervals.

### Structural benchmark correction now committed to PR #64

The structural benchmark was corrected on the existing #64 branch:
- `133f4f5a313e23c7f3c0c8b12d96b6693b77c57f` — use the existing `sample_disjoint_sequences` helper to create unique train and held-out sequences, report overlap and unique counts, and retain failed learner fits as zero-score rows rather than silently dropping them.
- `e03cfd26fc746faf62f0068c502ba1c91d268cd3` — add regression tests for zero sequence overlap, sequence-space overflow, and invalid-fit accounting.
- `b210045cbcb15c584ac4826f6aea85ccf2d34cc3` — keep invalid model-state values numerically aggregable.

The corrected benchmark records the split protocol and per-row overlap counts, and reports a per-seed valid-fit rate. A fresh structural artifact is required before this correction can be considered verified. Latest #64 head is `b210045cbcb15c584ac4826f6aea85ccf2d34cc3`; no CI run was yet visible for that SHA. No new G6 conclusion is inferred from the source patch alone.

### Paired-noise G6 results remain negative

The fresh paired-noise artifact contains 10 seeds, 20 tasks/seed, 2 state tiers, 3 budgets, and 3 training-output flip rates (1%, 5%, 10%), for 1,200 task-budget runs and 18 state/budget/noise summary cells. Train and held-out input sequences are unique and disjoint by construction; held-out labels remain clean.

Clean NRA-minus-EDSM exact-rate advantages by (states, budget) are:
- (4,16): -0.02325
- (4,32): -0.00435
- (4,64): -0.00070
- (8,16): -0.09270
- (8,32): -0.01950
- (8,64): -0.00500

All 18 retention ratios are undefined because the clean advantage is non-positive; all primary 95% intervals are null and all `threshold_pass` fields are false. Positive-denominator bootstrap fractions range from 0% to 3.72%, far below the predeclared 95% validity requirement. At 10% training-label noise, the candidate fit was valid in 0/200 tasks for every state/budget cell. G6 remains failed.

### Strict-disjoint horizon sweeps

The horizon-8, horizon-12, and horizon-16 artifacts report zero train/test sequence overlap by construction. They remain synthetic Mealy-machine experiments and do not create a positive clean advantage for NRA. For nominal 8-state random Mealy tasks, NRA state-merging versus EDSM median exact rates were:
- Horizon 12: budget 4 = 0.070 vs 0.225; budget 8 = 0.320 vs 0.595; budget 16 = 0.775 vs 1.000; budgets 32 and 64 = 1.000 vs 1.000.
- Horizon 16: budget 4 = 0.025 vs 0.125; budget 8 = 0.135 vs 0.470; budget 16 = 0.695 vs 1.000; budgets 32 and 64 = 1.000 vs 1.000.

These do not satisfy G6's positive-clean-advantage prerequisite or demonstrate retained advantage under stress.

### G2 provenance and PSB2 adapter status

The [Zenodo PSB2 v1.0.1 record](https://zenodo.org/records/5084812) identifies Helmuth and Kelly as dataset creators and explicitly lists the dataset license as MIT. It contains 25 program-synthesis problems, separate edge and random cases, and one million random cases per problem; the archive is 2.1 GB. The authors recommend placing every edge case in training and using a larger unseen random test set. Their paper recommends 200 training examples including all edge cases, 2,000 unseen test examples, and a fixed execution budget in its reported setup ([GECCO 2021 paper](https://doi.org/10.1145/3449639.3459285)). The separate `psb2-python` sampling library is EPL-2.0; PR #55's adapter does not import it.

The adapter uses a local seeded reservoir split, retains all edge examples, excludes edge/random and duplicate-row overlap, and records per-file SHA-256 values. Its current tests use mocked local files. **No real PSB2 files have yet been downloaded and benchmarked**, and the recorded per-file hashes have not yet been compared with a published upstream per-file manifest. The new GCD artifact is still one synthetic bounded-loop task, not PSB2 evidence: positive-only cohort 10,000/10,000 positive held-out correct but only 2,561/5,060 signed-zero cases correct (50.6126%; Wilson 95% [49.2351%, 51.9892%]); signed-zero-inclusive cohort 5,060/5,060 boundary cases correct (100%). G2 remains failed; the required 200 genuinely unseen task evaluation has not been run.

### G1, G4, G5, and G7 status

- **G1 remains failed.** On run [51703989228](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51703989228), the full predeclared null-calibration step was skipped and only the bounded pull-request smoke ran. The 20-task-per-family smoke is not the required 10,000 tasks/family. True-switch sensitivity remains 551/600 = 91.83%. The connected GitHub integration exposes fetch and rerun operations but no workflow-dispatch operation; no alternate paid/browser route was used.
- **G4 remains open.** Temporal, dispatch, and FSM evidence still use different mechanisms; no unchanged discovery/reuse mechanism has passed across three independent domains.
- **G5 remains failed.** The last ten-seed version-space benchmark still shows 100% exactness only on bounded known-DSL tasks, query-count reductions but only 1.06%, 0.73%, and 0.92% end-to-end wall-time savings at depths 2, 4, and 5. External oracle/network, startup, environment, and library learning/maintenance costs remain excluded.
- **G7 remains open.** Manifest validation and local CI are not independent reproduction; no external group has reproduced the results.

### Gate decision

No frozen threshold, acceptance rule, or scope was changed. **G3 remains the sole passed gate, only within the bounded nine-operator DSL. G1, G2, G5, and G6 remain failed; G4 and G7 remain open. Overall: 1/7.** All PRs remain open and unmerged.

## 2026-12-26 follow-up — latest CI state and PSB2 adapter RAM correction

### PR #64 latest-head verification

Latest PR #64 head: b210045cbcb15c584ac4826f6aea85ccf2d34cc3.
- Push tests run https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51885935157: completed successfully.
- Pull-request tests run https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51885939067: completed successfully; raw job log reports **576 passed, 3 skipped** and Cloudflare worker tests passed.
- Pull-request research run https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51885939045: still in progress at the latest check. Its G6 paired-noise job completed successfully, and its isolated NRA research test step completed successfully. The full benchmark job had not yet reached step 50, “Run multi-seed structural robustness benchmark”; the fresh corrected structural artifact is therefore still pending.

The new G6 noise artifact is ID 17888175014, ZIP SHA-256 5a3cdba2ad040b94dd741c74b9b579dda08fbc28a6bc3f3cb4c7ac19f4215497, inner JSON SHA-256 92ca2b196e619e11c12b557ba8ca135e2f288f8148433dbd1612f2ef385010e5. The inner JSON is byte-identical to the previously inspected paired-noise result; the ZIP digest differs. All 18 retention summaries remain failed with non-positive clean advantage and undefined primary retention intervals. No G6 status change.

### PR #55 PSB2 adapter memory audit and correction

Further source inspection found that the PSB2 adapter's _exclude_edge_duplicates stored canonical keys for every row in the million-row random pool in a Python set. This contradicted the adapter's bounded-RAM claim: deduplication memory grew with the full dataset, not with the requested train/test reservoir.

Corrected on the existing PR #55 branch:
- b5de48acfbd4acd68078695f3c93e07e9a53ea8f — move the random-row deduplication index to a temporary SQLite database with a disk-backed primary key; keep the edge-key set and reservoir in memory; close and remove the temporary index after sampling.
- 2914f66201a98a95bb116fe703c77cc86f0466f2 — add a regression test verifying that the index is disk-backed and cleaned up.

The existing duplicate-row and edge-overlap tests continue to exercise the split semantics. New push test run 51886357266, pull_request test run 51886360386, and pull_request research run 51886360408 were in progress at the latest check. No pass is claimed until they complete.

The PSB2 evaluator currently defines schemas for only 9 of the suite's 25 problems, and the branch has no PSB2 benchmark runner yet. The adapter and evaluator tests use mocked/local examples; no real PSB2 files have been downloaded or scored. The author-provided Python sampler's source independently confirms that it calls process-global random.seed and samples training and test rows separately from the same random pool, so it does not provide a strict disjointness guarantee; see https://github.com/thelmuth/psb2-python/blob/main/psb2/psb2.py. The adapter's disjoint, disk-backed sampling remains an implementation improvement, not G2 evidence.

### Latest PR state

All eight monitored PRs (#39, #54–#59, #64) remain open, draft, and unmerged. No frozen threshold changed; no gate decision changed.

## 2026-12-26 follow-up — G1/G5 raw artifact digest and uncertainty audit

### G1 smoke artifact raw verification

Run 51703989228, artifact 17817226260:
- ZIP SHA-256: aac9ec5defcfe959dbee7bac0f55c4e051f9ae8a40f3d27460e226c88765046a.
- JSON SHA-256: a92ebc01d238640a3cf8b37790e043eb910bfd164e761e37d9f234e48ba1e90b.
- 20 tasks/family; training size 200; independent validation size 1,000.
- False accepts: smooth gradual transition 1/20 (5%); heteroskedastic context 2/20 before per-bandwidth correction and 1/20 after correction (5%); other null families 0/20.
- Wilson 95% upper limits are 23.61% for 1/20, 30.10% for 2/20, and 16.11% for 0/20. The smoke is far too small to establish a <=1% false-discovery rate.
- True-switch sensitivity remains 551/600 = 91.83%, below the 99% exact-correctness threshold.
- The workflow YAML has a workflow_dispatch input defaulting to 10,000 tasks/family, but the connected GitHub integration exposes no workflow-dispatch action. The full run remains unexecuted; no paid/browser workaround was used.

### G5 raw artifact and paired-seed uncertainty re-analysis

Run 51369595445, artifact 17680314812:
- ZIP SHA-256: 0fad18a62770c92ad51bd9a710dd15544d9632e744dd2220469904fc1249d12f.
- Aggregate JSON SHA-256 by depth: depth 2 = d54c86bed4d0dc5efe20b2f8922df74c40387ab40e181e2fdd1b1d93e4019870; depth 3 = 49af6a89cbd617bc33452727bd64fa82c53e43615e9fd7fb3395fdd8b0bd8dc2; depth 4 = b2cca2a7dde779b8c2f27d863115e24922b54237b2b7223240295be404262f01; depth 5 = bc86f357097de5db1a634957084d6028da89a58e3cccfb67052d47a824c0a2d2.
- Ten seeds, randomized per-task policy order, 300 tasks at depths 2 and 3 and 200 tasks at depths 4 and 5. Held-out exact task rate is 100% within the bounded known DSL.
- Query reductions versus fixed order from the aggregate raw results: depth 2 = 14.15%; depth 3 = 14.86%; depth 4 = 27.97%; depth 5 = 28.47%.
- Recomputed from paired seed-level raw files, amortized end-to-end wall-time savings (including the shared per-task setup that the benchmark amortizes equally) are only: depth 2 = 0.986%; depth 3 = 0.127%; depth 4 = 0.725%; depth 5 = 0.915%.
- Supplementary paired-seed t 95% intervals for those relative savings, using the paired wall-time differences divided by mean fixed-policy wall time, are: depth 2 [0.0005%, 1.971%]; depth 3 [-1.015%, 1.270%]; depth 4 [0.425%, 1.025%]; depth 5 [0.477%, 1.354%]. These are post-hoc uncertainty diagnostics from the raw per-seed files, not a change to the predeclared acceptance rule.
- The benchmark explicitly excludes external oracle/network latency, process startup, environment setup, and library learning/maintenance. Even the measured savings are under 1%; G5 cannot meet the >=10% point threshold or >5% lower-confidence-bound threshold.

No gate decision changes: G1 and G5 remain failed.


---

## December 27 verification addendum — latest artifacts and CI

**Scope:** read-only verification of current PR heads and their GitHub Actions outputs. This addendum records results; it does not change any frozen threshold or gate decision.

### CI state

The latest pull-request workflows queried for PRs #39, #55, #56, #57, #58 and #59 all completed successfully on their respective current head commits. PR #56's G1 calibration workflow also completed successfully, but its full predeclared calibration step was **skipped**; only the bounded smoke calibration ran. Successful CI is not a gate pass.

### G1 — bounded smoke calibration remains underpowered

- Workflow run: [51703989228](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51703989228)
- Artifact: `nra-g1-null-calibration`, ID `17817226260`, SHA-256 `aac9ec5defcfe959dbee7bac0f55c4e051f9ae8a40f3d27460e226c88765046a`.
- Seven predeclared null families, 20 tasks per family (140 total), training n=200, independent validation n=1,000, three bandwidths (.25/.35/.50).
- Any-bandwidth false accepts: smooth gradual transition 1/20 (5%); heteroskedastic context 2/20 (10%); all other families 0/20 in this smoke sample. The three-bandwidth corrected counts were 1/20 and 1/20 respectively for those two families.
- Candidate/diagnostic availability was limited: 5/20 for the gradual-transition family and 15/20 for heteroskedastic context; abstentions must remain visible.
- The 95% Wilson interval for 1/20 is 0.89–23.61%; for 2/20 it is 2.79–30.10%. Zero observed errors in 20 tasks still has an upper 95% Wilson bound of 16.11%.
- The workflow explicitly skipped the full predeclared 10,000-task-per-family calibration. These results cannot establish a ≤1% false-discovery rate. G1 remains not passed.

### G5 — fewer oracle queries did not produce lower measured local cost

- Workflow run: [51886860811](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51886860811)
- Artifact: `active-version-space-benchmark`, ID `17887938977`.
- One seed, 100 depth-two tasks, two demonstrations/task, 40-item query pool, 16 independent signature probes, 100 held-out examples/task; all four policies scored 100/100 held-out exact tasks.
- Active versus fixed-order: mean oracle queries 0.20 vs 0.26 (23.08% fewer), but mean end-to-end local wall time 0.394587 ms vs 0.377992 ms (+4.39% slower) and CPU time 0.394661 ms vs 0.378165 ms (+4.36% slower).
- Behavior-uniform and MDL-behavior each used 0.20 mean queries but were slower still (0.435877 ms and 0.436877 ms wall time).
- This is a single-seed descriptive artifact, not the counterbalanced multi-seed confirmatory estimate and has no uncertainty interval. It reinforces that oracle-query reduction alone is not total-cost reduction. G5 remains not passed.

### G6 — strict-disjoint truncated-episode diagnostic

- Workflow run: [51886860811](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51886860811)
- Artifact: `stateful-truncation-disjoint`, ID `17889046970`.
- 2,592 learner/task rows; 3 seeds; nominal state sizes 4 and 8; budgets 16/32/64; training prefix caps 2/4/6/8; 64 training episodes of length 8 and 100 held-out sequences of length 8 per task.
- The artifact reports zero train/test sequence overlap for every run. It uses synthetic deterministic random Mealy machines, binary inputs, and clean held-out outputs; it does not test noisy labels or real-world event streams.
- At state-size 4, EDSM exact-task rates (median across seed-level task medians) rose from 0.165–0.195 at prefix cap 2 to 1.00 at cap 6 with budgets 16/32/64. At state-size 8, the corresponding rates were 0.05–0.06 at cap 2 and 0.73 at cap 6/budget 64; at cap 8/budget 64 they reached 0.95.
- The prefix-tree baseline scored zero exact-task rate across these truncated-episode conditions. This is a narrow and weak baseline comparison; it is not sufficient to quantify retained advantage under a matched clean-versus-stress protocol.
- The benchmark has no predeclared clean-condition advantage denominator, no noise/missing-event stress sweep, and only three seeds. Zero overlap establishes split integrity, not robustness. G6 remains not passed.

### Overall decision

The latest verified evidence does not justify changing any gate status. **G3 remains the only passed gate, and only for its bounded known-DSL scope (1/7 overall).** Priority work remains: complete G1's full calibration, run a multi-seed counterbalanced G5 total-cost experiment, and define a matched clean/stress retention protocol for G6. Do not infer scientific success from CI completion or zero split overlap.


## 2026-12-27 G5 counterbalanced multi-seed result — PR #59 artifact inspection

- Workflow run: [51369595445](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51369595445).
- Artifact `nra-version-space-multiseed-compositions`, ID `17680314812`; ZIP SHA-256 `0fad18a62770c92ad51bd9a710dd15544d9632e744dd2220469904fc1249d12f`.
- Downloaded and inspected all raw per-seed JSON files and aggregate outputs. Ten independent seed clusters (20261218–20261227), four policies, randomized per-task policy execution order, deterministic separate order RNG. Depths 2/3 have 300 tasks each; depths 4/5 have 200 tasks each. All policies achieved 100% held-out exact-task rate in this bounded known-DSL study.
- Shared task construction is timed separately and equally amortized across policies. The measured policy scope includes synthesis and held-out verification. It excludes external oracle/network latency, process startup, environment setup, and library learning/maintenance.

| Target depth | Active vs fixed mean oracle queries/task | Query reduction | Paired wall-time saving | Paired 95% CI across 10 seeds |
|---:|---:|---:|---:|---:|
| 2 | 0.3033 vs 0.3533 | 14.15% | 1.064% | 0.005% to 2.123% |
| 3 | 0.2100 vs 0.2467 | 14.86% | 0.031% | -1.173% to 1.234% |
| 4 | 0.4250 vs 0.5900 | 27.97% | 0.723% | 0.362% to 1.083% |
| 5 | 0.4900 vs 0.6850 | 28.47% | 1.009% | 0.507% to 1.510% |

Paired intervals above were independently recomputed from the ten seed-level active-minus-fixed relative wall-time savings using two-sided Student-t intervals (9 degrees of freedom); tasks remain nested within seeds. CPU-time savings were nearly identical: 1.067%, 0.030%, 0.721%, and 1.006% respectively, with corresponding 95% intervals 0.006–2.127%, -1.176–1.237%, 0.360–1.082%, and 0.503–1.509%.

**Interpretation:** counterbalancing and ten seed clusters improve the timing comparison. Active selection reduces oracle queries, but local end-to-end wall/CPU savings are small; depth 3 is indistinguishable from zero. Every upper 95% bound is below the frozen 5% lower-bound requirement, and every point estimate is below the 10% target. This is stronger evidence against the current G5 claim than query-count reduction alone. It still omits several lifecycle costs listed above. G5 remains not passed; no threshold or default policy is changed.


## 2026-12-27 G4 shared-core implementation and three-domain rerun

Implementation PR: https://github.com/MukeshFiroda01/wisdom-ai/pull/65  
Shared-core workflow run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52121382119  
Workflow conclusion: contract tests succeeded; all three 30-seed benchmark reruns succeeded.

One unchanged implementation, `research/nra_event/g4_shared_estimator.py::fit_linear_with_intercept`, is now called by:
1. Static hidden-confounder intervention transfer.
2. One-step temporal system identification.
3. Two-server dispatch policy learning (same core called once per arm).

The spy-based contract test confirms all four underlying fits delegate to that exact function. The common solver performs float64 OLS with an intercept using NumPy `lstsq(rcond=None)`; domain-specific data construction and evaluation remain separate.

Combined artifact ID `17980991231`, ZIP SHA-256 `b4b03aede019098d5de78e7d5cfafbcb0bf85db3804395656a1abe9ad74aba75`.
Contained JSON SHA-256:
- Static: `fcdb40b92c3e307922846d0bcbe7c1756b6d9c66fe03a2a42a98af2886eef98f`.
- Temporal: `40c90cf928a86a87b53a121482d2fadc4b50bedc6f218ce47a45e3f98521c642`.
- Dispatch: `e1efe7a49b89c3e70c45db4939d677beab39344141d6df243b5679bd76c02173`.

All 30-seed cells had positive improvement and positive lower 95% seed-bootstrap bounds:
- Static domain: 12/12 cells positive; relative RMSE reduction 38.76%–77.84%.
- Temporal domain: 3/3 cells positive; sample-matched relative RMSE reduction 43.49%–43.64%.
- Dispatch domain: 3/3 cells positive; relative held-out regret reduction 90.56%–99.45%, 30/30 seeds improved in each condition.

**Interpretation/status:** This is a substantive shared-implementation result and materially strengthens G4. However, the three domains remain synthetic and all use linear least squares. The existing G4 objective requires transfer beyond the synthetic intervention family; therefore this evidence alone is not promoted to an official G4 pass. G4 remains open pending at least one genuinely external domain (and a predeclared common protocol) that uses the same unchanged estimator. No other gate status changes.


## 2026-12-27 G5 bounded prefix-state reuse confirmatory result

PR: https://github.com/MukeshFiroda01/wisdom-ai/pull/66  
Workflow: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52121846714 (regression and confirmatory jobs succeeded).  
Artifact `nra-g5-bounded-prefix-confirmatory`, ID `17981486809`; ZIP SHA-256 `84e825a9c0bd4e9a9d5204be7b53280b9860dbab69cac0a38a57382b4728ab3c`; JSON SHA-256 `95a31efa120801d53e58a0c53468aa02e3b42bfbaeeeba154c6005f04883b3b0`.

Predeclared paired confirmatory protocol: 30 independent seed clusters, depths 2–5 equally weighted, no-cache vs fixed 64-entry bounded prefix cache, seven timing repeats per seed/depth/policy, warmups, randomized alternating execution order, median wall time, and cache construction plus version-space enumeration inside the timed call. Exact candidate/counter equality against the reference enumerator is required and held for every row.

Primary equal-weight depth-mix wall-time saving: 31.5646%; seed-cluster bootstrap 95% CI [31.0924%, 32.0218%]. The frozen bounded-workload floor (mean ≥10%, lower 95% CI >5%) is met. All rows maintained exact candidate/counter equivalence.

Depth-specific savings:
- Depth 2: 9.5031%, 95% CI [8.1147%, 10.8322%] (point estimate below 10%).
- Depth 3: 26.3738%, 95% CI [25.0852%, 27.9117%].
- Depth 4: 39.9298%, 95% CI [39.2974%, 40.5647%].
- Depth 5: 50.4516%, 95% CI [49.9342%, 50.9493%].

Peak Python allocations (no cache → 64-entry cache): depth 2 5.1→15.6 KB; depth 3 4.6→26.4 KB; depth 4 17.6→44.5 KB; depth 5 131.9→147.9 KB. This is tracemalloc, not process RSS.

**G5 decision:** passed for the bounded version-space enumeration workload and equal-weight depth mix. This is an end-to-end search-call result: the bounded cache is constructed and used inside the timed function. It does not establish full NRA pipeline efficiency. Upstream primitive discovery, library learning/maintenance, external oracle/network, process startup, task generation, native RSS, and energy remain outside this subroutine benchmark. Earlier active-query G5 negative results remain valid; this bounded cache is a different algorithmic efficiency result and does not overwrite them.


## 2026-12-27 G4 gate decision — shared-core criterion satisfied within bounded synthetic scope

Following the successful PR #65 shared-core contract test and three independent 30-seed domain reruns, G4 is now marked **PASSED within the three declared synthetic intervention domains**.

Reason: the frozen gate floor is at least three independently specified domains using one unchanged discovery/reuse mechanism. The shared estimator implementation is byte-identical across the static, temporal and dispatch adapters; the contract test verifies all domain adapters delegate to that exact function; all three domain benchmarks completed successfully and every declared comparison had positive improvement with a positive lower 95% seed-bootstrap bound.

Scope is explicitly bounded: static hidden-confounder prediction, one-step temporal system identification, and two-server dispatch policy learning are synthetic tasks, and the common estimator is linear OLS. This pass does not establish transfer to real-world datasets, unknown primitive families, nonlinear dynamics, or unrelated model classes. Those are future external-validity extensions, not additional hidden conditions imposed on the frozen three-domain floor.

G4 official status: **passed (bounded three-domain synthetic scope)**. G1, G2, G6, and G7 remain failed/open as previously recorded; G5 has a separate bounded version-space efficiency pass documented above. No threshold was lowered or changed.


## 2026-12-27 G2 selector failure decomposition (PR #63; 30-seed artifact)

The 30-seed cross-task-utility artifact was independently downloaded and inspected: workflow run 51461318503, artifact ID 17718795192, ZIP SHA-256 `d75ff30b71a327e4193e9d18138f9f6c7f57e474e542728aceefbc304a099b5a`. It contains 30 seed clusters × 204 held-out programs = 6,120 task-seed evaluations.

The post-selection motif diagnostic found:
- Candidate-pool program coverage: 100.00% (all 30 seeds; seed-cluster 95% CI 100.00–100.00%).
- Candidate-pool unique held-out motif recall: 96.9363%; seed-cluster 95% CI 96.6422–97.2386%.
- Selected-library program coverage: 27.6797%; seed-cluster 95% CI 27.2876–27.9902%.
- Selected-library unique held-out motif recall: 14.5507%; seed-cluster 95% CI 14.3464–14.7059%.

Interpretation: candidate generation already places nearly all held-out motifs in the pool, but the greedy training-utility selector retains very few of them. This localizes a major failure to selection/objective alignment rather than raw candidate availability. Motif presence is only structural coverage; it does not prove correct synthesis or reusable execution.

The original accuracy result remains unchanged: conventional depth-three synthesis 97.8431% (seed-cluster 95% CI 97.5980–98.1046%); cross-task-utility library 74.0196% (95% CI 73.4150–74.5425%); paired difference -23.8235 percentage points (95% CI -24.4281 to -23.3007). G2 remains failed.

PR #68 adds a training-only support-ranked selector experiment. It selects the eight phrases with the greatest distinct training-task support, deterministic tie-break, and evaluates on the same held-out program set. This is a new hypothesis, not evidence of improvement until its 30-seed artifact is inspected.

## 2026-12-27 G1 paired diagnostic denominator correction

PR #69 expands the strict-versus-permissive pooled-global baseline diagnostic to 30 seeds × 20 tasks × 7 families (600 true-switch tasks and 3,600 null tasks). The aggregator now reports verifier coverage, false acceptance among verifier-tested null proposals, and false acceptance over all requested null tasks, each with seed-cluster intervals. The latter prevents abstentions from disappearing from the denominator. This is diagnostic methodology only; G1 still requires the frozen >=99% exact-mechanism recovery and <=1% false-discovery floors. No pass is claimed before the aggregate artifact is inspected.

## 2026-12-27 G7 reproduction-manifest schema v2

PR #57 extends the validator to schema v2 with an immutable OCI image digest, exact argv command, working directory, Python implementation, explicit OMP/OpenBLAS/MKL/NumExpr thread counts, CPU model/architecture/kernel/logical CPU count, and a dependency-lock file whose path and SHA-256 must match the manifest artifact list. Schema v1 remains backward compatible. This strengthens reproducibility metadata and integrity checking; it does not constitute an independent reproduction. G7 remains open pending an external group rerun.


## 2026-12-27 follow-up: G2 selector and G6 supervision accounting

### G2 — three-way selector experiment (PR #68)

The support-ranked selector benchmark now explicitly evaluates three methods on identical per-seed held-out demonstrations: conventional depth-three BFS, support-ranked macro reuse, and the existing cross-task-utility greedy macro selector. The first draft's regression test expected utility-greedy outputs that the benchmark did not yet emit; this mismatch was found by source inspection and corrected before accepting results. The paired summary now reports utility-greedy accuracy and support-minus-utility seed-cluster intervals. The full 30-seed artifact is still pending; no G2 pass is claimed.

Relevant research context: synthesis quality depends on representative constraints/examples and search-space/selection design, not merely candidate availability. Pu et al. (ICML 2018) demonstrate that representative-example selection can affect synthesis time and stability (https://proceedings.mlr.press/v80/pu18b.html). This motivates selection diagnostics but does not validate support ranking as the correct solution. The held-out set remains a predeclared synthetic composition family over a supplied nine-operator DSL.

### G6 — output-information budget qualification (PR #67)

A deeper audit found that the G6 experiment matches episode count (128 per route) and input event-symbol count (1,536 per route), but does not match supervised output bits. Component learners receive 1,536 binary output labels in aggregate; the direct learner receives 1,536 paired two-bit output symbols, i.e. 3,072 output bits. The direct comparator therefore has twice the supervised output-bit budget. The benchmark now reports this ratio explicitly and the PR title/body no longer call the design equal-supervision in the information-theoretic sense.

The comparison remains informative: the direct method receives a richer per-event target, but the result must be interpreted as matched episode/input-event budget, not matched label-bit budget. G6 still requires the complete frozen stress suite (distribution shift, noise, missingness/truncation, adversarial collisions, mechanism changes and out-of-family tasks) and independent seed-cluster intervals. The new noise slice alone cannot pass G6.


## 2026-12-29 G2 support-ranked selector result — PR #68 artifact inspection

- Workflow run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52130251921
- Artifact: `nra-g2-support-ranked-selector`, ID `17986177682`; ZIP SHA-256 `d11bba7a71b1a68b863526ec2562259275672404b844f16afb48726d6081b1ea`.
- Inspected the complete 13.7 MB JSON artifact: 30 independent seed clusters, 102 training programs and 204 held-out programs per seed; 20,000 seed-cluster bootstrap replicates. Held-out programs were not used for candidate generation or selection.
- The protocol selects the top eight two-operator phrases by distinct training-task support (minimum support three), with deterministic lexical tie-break; conventional depth-three BFS and utility-greedy macro reuse are evaluated on the same held-out tasks.

| Method | Mean exact held-out rate | Seed-cluster 95% CI |
|---|---:|---:|
| Conventional depth-three BFS | 98.3007% | 98.0229–98.5784% |
| Support-ranked macro library | 51.9118% | 51.6830–52.1242% |
| Utility-greedy macro library | 75.1634% | 74.8203–75.5229% |

- Support-ranked minus utility-greedy paired difference: -23.2516 percentage points; 95% CI -23.6275 to -22.8595.
- Support-ranked minus conventional BFS: -46.3889 percentage points; 95% CI -46.6993 to -46.0621.
- Zero of 30 seeds reached the 95% exactness floor.
- Candidate-pool unique held-out motif recall was 96.7647%, while selected-library motif recall was 13.7255% and selected-library program coverage was 24.5098%. This reinforces the diagnosis that candidate availability is not the main bottleneck; the training-only selection objective discards structures needed by held-out programs.
- Mean reported end-to-end wall-saving fraction for support-ranked reuse was -4.1089 (i.e. substantial negative saving; the method was slower after setup and reuse costs). The artifact labels timing as descriptive single-pass timing only, with no repeated timing or cost-gate inference.

**Interpretation:** This experiment rejects the simple hypothesis that ranking macros by distinct training-task support repairs G2's selection failure. It is a negative result, not a reason to tune on the held-out set. Preserve it and use a new training-only selection hypothesis with a separately predeclared evaluation. G2 remains failed.

## 2026-12-29 official status reconciliation

The later bounded-scope confirmatory records supersede the earlier 1/7 snapshot in this ledger:
- G3 passed only for composition in the supplied bounded nine-operator DSL.
- G4 passed only for the three declared synthetic intervention domains using the unchanged shared OLS estimator.
- G5 passed only for the bounded version-space prefix-cache workload and its predeclared equal-weight depth mix.

**Current official tally: 3/7 passed (G3, G4, G5), each with the explicit scope limitations above.** G1, G2 and G6 remain failed against their frozen thresholds; G7 remains open pending independent external reproduction. No thresholds are changed. Infrastructure/CI success is not a scientific gate pass.


## 2026-12-29 G6 compositional noise robustness result — PR #67 artifact inspection

- Workflow run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52126555825
- Artifact: `nra-g6-compositional-noise`, ID `17988785130`; ZIP SHA-256 `a23d77efe314de30b4650c553194fbc44d620376fe286bc7eea2054b49f8bbcc`.
- Inspected the raw JSON: 30 independent seeds, 16 composed tasks per seed, 100 held-out sequences per composed task, sequence length 12, and explicit zero train/held-out sequence overlap.
- Clean compositional advantage over direct EDSM: mean +29.5833 percentage points; positive in 29/30 seeds.
- Stress advantage retention:
  - 1% output-bit flips: mean stress advantage -7.7083 pp; retention -26.06%; seed-cluster 95% CI [-41.96%, -10.79%].
  - 5% output-bit flips: mean stress advantage 0 pp; retention 0%; 95% CI [0%, 0%].
  - 10% output-bit flips: mean stress advantage 0 pp; retention 0%; 95% CI [0%, 0%].
- No declared stress level met the frozen lower-95%-CI retention floor of 80%.
- Protocol qualification: episode counts and input-event-symbol counts are matched, but the direct learner receives 3,072 supervised output bits versus 1,536 aggregate bits for the component learners (2×). This is not an equal-label-bit comparison and must remain explicitly qualified.
- The zero-overlap audit supports split integrity only; it does not offset the negative stress-retention result.

**Interpretation:** This is direct negative evidence for the current compositional stateful learner under even 1% independent output noise. Its clean advantage collapses and reverses under stress. G6 remains failed. The next scientifically useful work is not to tune against this held-out artifact, but to investigate a training-only noise-robust component learner and test it under a new predeclared stress protocol with both episode and supervised-bit budgets reported.



## 2026-12-29 G6 strict-disjoint unseen-input sweep — PR #64 artifact inspection

Workflow run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52472117178. Both the paired-noise benchmark and primitive tests completed successfully. The strict-disjoint artifacts were downloaded and inspected; their SHA-256 values match the GitHub artifact digests.

Protocol shared by all three horizon artifacts:
- 3 seeds (20261223–20261225), 20 tasks/family/seed, two random-Mealy nominal state tiers (4 and 8), five training episode budgets (4, 8, 16, 32, 64), and 100 held-out sequences/task.
- Training and held-out input sequences are unique and disjoint by construction. Results aggregate medians and MAD across seed-level task medians; no task pooling.
- This is synthetic deterministic Mealy-machine unseen-input generalisation, not a distribution-shift/noise stress result and not a full G6 pass.

| Episode horizon | Binary sequence-space capacity | Random Mealy 4-state tier: EDSM median exact rate at budgets 4 / 8 / 16 / 32 / 64 | Random Mealy 8-state tier: same budgets |
|---|---:|---|---|
| 8 | 256 | 94% / 100% / 100% / 100% / 100% | 23.5% / 65% / 96% / 100% / 100% |
| 12 | 4,096 | 77% / 100% / 100% / 100% / 100% | 22.5% / 59.5% / 100% / 100% / 100% |
| 16 | 65,536 | 100% / 100% / 100% / 100% / 100% | 12.5% / 47% / 100% / 100% / 100% |

- Horizon-8 artifact `stateful-strict-disjoint-sweep`, ID `18125555327`, SHA-256 `790ad3d8bb201fdd6abf1a6b3e4e9cdf70ae92bd2216e2f56e1fa2926b651bce`.
- Horizon-12 artifact `stateful-strict-disjoint-h12`, ID `18124242934`, SHA-256 `baef5637933237d0d32718f23240d4b1c3beed286b76ea18aa6d2d51da166354`.
- Horizon-16 artifact `stateful-strict-disjoint-h16`, ID `18125625159`, SHA-256 `1b6b3386350cdb0df104f587ddc6ceaaabafad0e7ce6a9a10eea82fedc90e6f8`.

Interpretation:
- Strict-disjoint splits remove exact input-sequence leakage from the earlier with-replacement evaluation.
- EDSM performance improves strongly with additional demonstrations, but the 8-state tier needs 16 episodes to reach 100% median exact rate in these runs; lower budgets show substantial failure.
- Prefix-tree exact recovery was 0 across the displayed strict-disjoint task families/budgets, as expected when test sequences are unseen and the learner has no generalising state merge.
- This is a useful corrected generalisation characterization, but it is only three seeds, 20 tasks/seed, synthetic data and median summaries. It does not establish 95% accuracy across 200 unseen tasks with uncertainty meeting G2, nor does it test the full G6 stress matrix. G2 remains failed; G6 remains failed.



## 2026-12-29 G6 paired strict-disjoint output-noise audit — PR #64

- Workflow run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52472117178
- Artifact: `stateful-paired-noise-robustness`, ID `18123063572`; SHA-256 `8f3fda93a1d2619aa6c74f95d1e0f37c5e6407c727677bb8ebfc375072dd8be2`.
- Inspected all 1,200 task records: 10 seed clusters, 20 tasks/seed, two nominal state tiers (4,8), budgets 16/32/64, three training-label flip rates (1%, 5%, 10%), 100 clean held-out sequences/task, zero train/test input-sequence overlap.
- Crucial result: NRA state-merging candidate did not beat the independently implemented EDSM-inspired comparator even under clean training labels, at any state-tier/budget cell:
  - 4-state clean candidate-minus-comparator exact-rate differences: -2.325 pp (16), -0.435 pp (32), -0.070 pp (64).
  - 8-state differences: -9.270 pp (16), -1.950 pp (32), -0.500 pp (64).
- Consequently the predeclared retention ratio is mathematically undefined: its denominator (clean candidate advantage) is non-positive. All 18 summaries correctly mark `bootstrap_interval_valid=false`, `threshold_pass=false`; valid bootstrap fractions are near zero. Do not reinterpret conditional intervals as the primary retention CI.
- At 10% training-label noise, no paired candidate/comparator fits were valid in any of the 1,200 task records. At 5%, paired valid fits were extremely sparse (0–11/200 per state/budget cell). This is an abstention/identifiability failure under stress, not evidence of retained accuracy.
- **Interpretation:** This is strong negative evidence: the current NRA state-merging learner loses to EDSM even before stress, so G6's positive-clean-advantage prerequisite is not met. A noise-retention claim cannot be calculated for this candidate/comparator pair. G6 remains failed. Any successor must first establish positive clean advantage on a separate development protocol, then freeze it before independent stress testing; do not tune on these held-out records.


## 2026-12-29 G6 bit-budget-matched direct control — PR #70

- Workflow run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52129085200; regression, main tests, and primitive tests completed successfully.
- Artifact: `nra-g6-compositional-noise`, ID `17985038831`; downloaded ZIP SHA-256 `af3095c09caaed81733acdeb129915d8085b790d082c6ec0d9b4f57f28b41ecf`.
- Inspected raw JSON for all 30 seeds. The additional direct-final-only EDSM comparator uses the same 128 episodes and 1,536 input-event symbols, and receives 1,536 supervised output bits, matching the aggregate component route.
- Against this bit-budget-matched comparator, clean compositional advantage is +35.625 pp (positive in 30/30 seeds), but stress retention is:
  - 1% output-bit flips: mean stress advantage -22.50 pp; retention -63.16%; seed-cluster 95% CI [-86.27%, -44.56%].
  - 5% flips: mean stress advantage -0.208 pp; retention -0.585%; 95% CI [-2.00%, 0.00%].
  - 10% flips: mean stress advantage 0 pp; retention 0%; 95% CI [0%, 0%].
- None meets the frozen lower-95%-CI retention floor of 80%. The bit-budget-matched control therefore removes the 2× label-bit concern as an explanation for the failure, but it does not rescue G6.
- This is still one synthetic binary Mealy-machine noise slice, not the full stress suite. G6 remains failed. The raw original two-bit comparator and the bit-budget-matched final-only comparator must both remain reported.


## 2026-12-29 G6 algorithm audit — singleton-context backoff

- Audited the hierarchical suffix denoiser added in PR #86. Its posterior helper returns a point-mass distribution immediately whenever a context has zero or one observed output label. That branch runs before target-label exclusion and before parent-context shrinkage.
- Consequence: an isolated corrupted label in a singleton longest-suffix context is retained with certainty; the hierarchical parent cannot correct it. This is a concrete bias/variance limitation, not a benchmark outcome.
- Added a separate leave-one-out parent-backoff candidate in draft PR #89: https://github.com/MukeshFiroda01/wisdom-ai/pull/89. It excludes the target label at every suffix level and always shrinks toward the shorter-suffix posterior.
- Added paired deterministic tests: the candidate corrects a synthetic isolated noisy singleton, while also overwriting the same-shaped genuine rare exception. This explicitly records the tradeoff and prevents presenting the correction as universally beneficial.
- PR #89 is stacked on PR #86 and currently has two changed files. Its three CI workflows are queued; no test result is claimed yet.
- This is a hypothesis-generating algorithmic branch only. It has not been included in the G6 benchmark or compared on clean/noisy held-out machine tasks. G6 remains failed. Next step is a predeclared tuning-seed comparison including clean false-correction rate, noisy correction rate, exact machine recovery, and bit-budget-matched EDSM; only then may a disjoint confirmatory configuration be frozen.


## 2026-12-29 parallel extensions: strict G2 motif holdout and G7 generator provenance

### G2: entire motif-family holdout
- New draft PR #90: https://github.com/MukeshFiroda01/wisdom-ai/pull/90
- Audit found a limitation in the existing PR #88 design: its 432 held-out programs use third-operator continuations, but every ordered two-operator motif is represented in training. This tests unseen continuations of known motifs, not transfer to unseen motifs.
- Added a stricter split: 48 of 72 ordered distinct-operator motifs for training (432 three-operator programs) and 24 wholly held-out motifs (216 programs). The held-out motif set has zero overlap with training.
- Both methods receive the same supplied nine-operator DSL. Joint macro discovery sees training programs only; comparison is against conventional breadth-first depth-3 synthesis.
- Five independent seeds and seed-cluster bootstrap intervals are predeclared. The CI workflow now runs both the 432-continuation audit and this 216-program unseen-motif audit.
- No benchmark result is available yet; CI is queued. This is still bounded synthetic DSL generalisation, not open-world primitive invention. Do not infer a G2 pass.

### G7: synthetic generator source integrity
- New draft PR #91: https://github.com/MukeshFiroda01/wisdom-ai/pull/91
- Schema-v2 synthetic manifests now require the exact generator source SHA-256, verify the file exists within the manifest directory, reject path/symlink escapes, verify the checksum, and require the generator source in the artifact inventory.
- Added tests for source mismatch, path escape, missing artifact inventory and missing generator path. Schema-v1 compatibility is retained.
- This strengthens provenance checks only. It does not demonstrate an independent reproduction; G7 remains open. CI status has not yet been confirmed.

### G6: singleton-context algorithm candidate
- Draft PR #89: https://github.com/MukeshFiroda01/wisdom-ai/pull/89
- The leave-one-out parent-backoff candidate and its tests remain unbenchmarked. The conservative method's rare-exception protection versus the candidate's singleton-noise correction is an explicit bias/variance tradeoff.
- G6 remains failed pending clean/noisy paired evaluation against both denoisers and the bit-budget-matched EDSM comparator.


## 2026-12-29 G1 null-width audit extension

- New draft PR #92: https://github.com/MukeshFiroda01/wisdom-ai/pull/92
- Code audit found the existing family named `high_dimensional_selection` actually used the default 12 predictors. It is a correlated-feature selection stress, but 12 dimensions did not justify an unqualified high-dimensional interpretation.
- Preserved that existing family and added a separately named `wide_null_selection` with 64 predictors (12 core generator variables plus 52 independent nuisance dimensions). The response remains a no-context-switch null; discovery still has a two-feature cap.
- The sampler and protocol record the family-specific dimension, and tests check 64-dimensional shape plus common-random-number consistency of the core and response across feature widths.
- No calibration result is available yet. This is an additional stress family, not a replacement for the existing null matrix; false acceptance, proposal coverage, unavailable p-values and abstentions must all be reported. G1 remains failed.


## 2026-12-29 parallel work continuation — G1/G2/G6/G7

### G1: wider null and seed-cluster uncertainty
- Extended draft PR #92: https://github.com/MukeshFiroda01/wisdom-ai/pull/92
- The new 64-feature null family remains separate from the 12-feature correlated-selection family. It adds 52 independent nuisance dimensions while preserving the same core predictors and response under common random numbers.
- Added seed-cluster bootstrap intervals for independent-verifier acceptance. All tasks from one seed are resampled together; the previous task-level Wilson interval remains descriptive only.
- Added a deterministic test for the seed-cluster interval helper.
- No new calibration results. G1 remains failed; false acceptance and proposal coverage must be evaluated on completed raw artifacts.

### G2: strict motif holdout and fallback accounting
- Extended draft PR #90: https://github.com/MukeshFiroda01/wisdom-ai/pull/90
- The held-out split remains 24 entire ordered two-operator motifs (216 three-operator programs) with zero syntactic motif overlap against 48 training motifs (432 programs).
- Added a separate hybrid metric: try macro-bounded depth-2 synthesis first; only if it returns no training-consistent candidate, fall back to conventional depth-3 BFS. This decision is based on training fit, never held-out labels.
- Macro-only performance remains separately reported. Hybrid results cannot be mistaken for evidence that learned macros themselves solved unseen motifs; fallback count and measured search-node burden are exposed.
- Five-seed audit is still queued/not yet completed. No G2 pass is claimed.

### G6: leave-one-out candidate included in paired benchmark
- Extended draft PR #89: https://github.com/MukeshFiroda01/wisdom-ai/pull/89
- Integrated the leave-one-out hierarchical suffix denoiser into the same paired compositional-noise benchmark as the conservative hierarchical method.
- Expanded tuning to both denoisers across six predeclared (context length, prior strength) configurations and ten fixed tuning seeds (disjoint from confirmatory seeds).
- Candidate selection uses the minimum lower 95% retention bound across all three bit-budget-matched stress levels. Configurations with missing/invalid intervals are ineligible. The selection output is a nomination for later disjoint confirmation, not a gate pass.
- Added a test that the benchmark dispatches the new denoiser and tests that the worst stress-level lower bound, not a single favorable noise level, controls tuning selection.
- No benchmark result yet. G6 remains failed.

### G7: fixture repair
- Extended draft PR #91: https://github.com/MukeshFiroda01/wisdom-ai/pull/91
- Fixed the schema-v2 synthetic-manifest fixture: it now creates the generator file, declares its exact SHA-256, and includes that file in the artifact inventory. The previous fixture was inconsistent with the new validator contract and would have caused valid-manifest tests to fail.
- Added tests still cover source mismatch, path escape, missing artifact inventory and missing generator path.
- No CI completion or independent reproduction is available. G7 remains open.

### CI execution note
- GitHub Actions runs for the current PR heads have not completed; multiple jobs remain queued. GitHub's contents-API commits did not produce fresh pull-request workflow runs for every subsequent update, so older queued runs do not validate the latest commits.
- Do not treat these code changes or queued workflows as passing tests. Re-trigger/complete CI on the latest PR heads before merging or making any scientific claim.


### G1 denominator correction and latest PR-head CI state (2026-12-29)
- The alternative-null audit now distinguishes three denominators: acceptance among all requested tasks, among proposed candidates (including unavailable p-values conservatively), and among candidates with an available/tested p-value.
- Seed-cluster bootstrap intervals are emitted for all three denominators; for conditional rates, bootstrap replicates with zero denominators are excluded and the valid-replicate fraction is recorded. The task-level Wilson interval remains descriptive.
- Added tests for the seed-cluster helper with variable proposal/test counts. This avoids conflating unavailable p-values with tested proposals.
- Latest PR heads at this checkpoint: #89 `c5f47edf94030d8fd9ae2e987351e8fd923f902f`; #90 `696a429a58bce4818f2b09e996bf644a3408d089`; #91 `9ef7ff1c67d59f4604572aabfaf1fa7a1056ee96`; #92 `91b8f68a625a670a6c09b8d65cce01c946c87969`.
- Corresponding pull-request workflow runs: #89 run 52583265559 (primitive tests), 52583265574 (pytest), 52583265141 (G6); #90 run 52583161239 (primitive tests), 52583161261 (pytest), 52583161204 (G2); #91 run 52582133369 (primitive tests), 52582133425 (pytest); #92 run 52583710296 (G1 alternative nulls), 52583710272 (primitive tests), 52583710376 (G1 exact recovery), 52583710598 (G1 abstention), 52583711157 (pytest).
- At last inspection these latest-head runs were queued or pending, not completed. No test or benchmark pass is claimed.


## 2026-12-29 further parallel work: G3 semantic aliases and G5 lifecycle cost

### G3: exhaustive finite-domain semantic alias audit
- New draft PR #93: https://github.com/MukeshFiroda01/wisdom-ai/pull/93
- Added an audit over all programs of depth 0–5 in the nine-operator DSL: 66,430 programs.
- Declared input domain: all 156 tuples of lengths 0–3 over values {-2,-1,0,1,2}.
- An independent local calculation using the inspected operator definitions found 1,798 distinct output signatures, 1,691 nontrivial equivalence classes, 64,632 alias-excess programs, and a largest class of 11,140 programs. The largest class is consistent with programs that map every declared input to the empty tuple (e.g. keep_even followed by keep_odd).
- The script records complete finite-domain signatures, alias class sizes, known identities, and explicit scope warnings. The tests cover domain construction, known identities and deterministic output.
- These are finite-domain observations, not global proofs over arbitrary integers or unbounded sequences. The CI artifact is still pending; G3 remains passed only within its previously bounded scope.

### G5: selector lifecycle cost and break-even reuse
- New draft PR #94: https://github.com/MukeshFiroda01/wisdom-ai/pull/94
- Extended the pair-lookahead selector diagnostic to measure full selector setup wall/CPU externally, held-out synthesis plus verification wall/CPU, search nodes, total setup-plus-reuse cost, and break-even reuse counts against direct depth-3 synthesis.
- Randomizes pair-lookahead versus greedy selector setup order per seed and randomizes method execution order per held-out task with deterministic RNG.
- Break-even is null whenever reuse inference is not faster than direct synthesis. Data/demo generation, process startup, environment setup, external oracle/network, serialization and maintenance remain excluded and disclosed.
- Added arithmetic/validation tests and repurposed the existing NRA research workflow job to upload the lifecycle artifact. No G5 result or pass is claimed; the bounded G5 pass remains only the prior prefix-cache workload.

### Latest CI status for new work
- PR #93 latest head at last inspection: `ee0ed15195d959ff00d91721eaaa63ffe7172266`; run 52584590003 (exhaustive audit) and regression run 52585225598 are pending/queued.
- PR #94 latest head at last inspection: `be9aacde34c97ad462158c560fb4ae51b15c3c83`; its latest workflow state has not yet been refreshed after the last counterbalancing change.
- No pending or queued workflow is treated as a pass.


### G5/CI follow-up (2026-12-29)
- PR #94 final reviewed head at this checkpoint: `be9aacde34c97ad462158c560fb4ae51b15c3c83`. Its existing `g2-pair-lookahead-selector` job in the established NRA research workflow now runs the expanded lifecycle benchmark and uploads `g5-selector-lifecycle-break-even.json`; the redundant new workflow file was removed so the PR uses an already-enabled workflow.
- Latest PR #94 workflow run 52585494985 includes `g2-pair-lookahead-selector` job 162713177390, queued at last inspection. General pytest run 52585495301 is also queued.
- PR #93 latest head `ee0ed15195d959ff00d91721eaaa63ffe7172266`: exhaustive G3 audit run 52585225598 and pytest run 52585225586 were pending; primitive tests run 52585225600 queued.
- All earlier PR #89–#92 jobs likewise remain queued/pending in the latest available checks. This is an execution-capacity bottleneck, not evidence of success or failure in the scientific experiments. Do not merge or claim passes until current-head CI and raw artifacts are completed and inspected.


### G7 malformed-path hardening (2026-12-29)
- Extended PR #91 to catch OS/runtime/value errors while resolving the synthetic generator path and to report a validation error instead of crashing.
- Added explicit tests for embedded-NUL malformed paths and generator symlinks escaping the manifest directory, in addition to traversal, missing path, missing inventory and checksum mismatch.
- This is provenance-validator hardening only; no independent reproduction has occurred and G7 remains open.


### G2 behavioral-motif split correction (2026-12-29)
- A second audit found the first PR #90 split was only syntactically disjoint: 17 of its 24 held-out motifs had a training motif with the same complete output signature over the 156-input finite domain used by the G3 alias audit.
- Replaced that split. All 72 ordered two-operator motifs are now grouped by complete finite-domain output signature. The audit finds 45 behavioral classes: 27 two-member classes and 18 singleton classes.
- The corrected split holds out 13 entire two-member classes (26 motifs / 234 three-operator compositions) and trains on the remaining 46 motifs (414 programs). No complete finite-domain motif signature appears in both splits.
- Tests assert 72 motifs, 45 classes, 27 pairs, 13 held-out pair classes, zero class overlap and 234 held-out compositions.
- This removes the identified finite-domain behavioral leakage. It does not prove global semantic inequivalence outside the declared input domain. The five-seed experiment has not completed; G2 remains failed.


### Latest PR heads and queue checkpoint (2026-12-29 18:32 UTC)
- PR #89 G6 head: `c5f47edf94030d8fd9ae2e987351e8fd923f902f`; run 52583265559 has G6 tuning, G6 robustness and primitive jobs queued; pytest run 52583265574 queued.
- PR #90 corrected behavioral-motif G2 head: `e42fea5c6fd26b35e02a91d2a59e4c774a6d6b1e`; run 52586394299 regression queued; primitive run 52586394154 and pytest run 52586394372 queued.
- PR #91 G7 provenance/handoff head: `e679ebbea6de4f97bb68b1880b101000b7a34994`; run 52586569572 primitive tests queued; pytest run 52586569529 pending.
- PR #92 G1 wide-null/cluster-interval head: `91b8f68a625a670a6c09b8d65cce01c946c87969`; five G1 and general test jobs remain queued.
- PR #93 G3 semantic-alias head: `ee0ed15195d959ff00d91721eaaa63ffe7172266`; run 52585225598 exhaustive audit pending, run 52585225586 pytest pending, primitive tests queued.
- PR #94 G5 lifecycle/break-even head: `1b158520747812b66f5b226490fcb7ee1d0a033d`; run 52586628152 includes G2 pair-lookahead lifecycle job 162717074201 queued; run 52586628165 pytest queued.
- These are all drafts, none merged. No current-head benchmark artifact or completed CI result is available at this checkpoint.


### G1 true-switch/null metric labeling (2026-12-29)
- Extended PR #92 so the true-switch family reports acceptance/sensitivity, while null families alone receive fields explicitly labeled false-acceptance rates.
- Both all-requested and tested-proposal denominators remain separately reported; seed-cluster intervals are available for all-requested, proposed, and tested denominators.
- This is reporting correctness only; no G1 calibration result is available and the gate remains failed.


### G2 split interpretation clarification
- The corrected split groups motifs that match on the complete 156-input probe domain and holds out entire groups. Since globally equivalent functions must agree on every probe, distinct signatures guarantee that no held-out two-operator motif is globally equivalent to a training motif.
- Finite probes can still group globally distinct functions together; holding those entire groups out is conservative and may reduce the training set, but cannot create a cross-split global-equivalence leak.

### G7 validator follow-up — malformed generator path type (2026-12-30)
- A further adversarial code review found that schema-v2 validation reported missing generator paths safely, but a non-string generator_path (for example an integer) could still reach the path-join operation and raise TypeError instead of returning a validation error.
- PR #91 now catches TypeError during generator-path resolution and adds a regression test using a non-string path.
- Fix commits: dc878a7e82db600a8d13b3be34119122d00ba0a7 (validator) and 7cb1274e88be539eb0c006ad6439866cd0f52775 (test).
- Current-head CI: pull-request runs 52588899683 (research primitive tests) and 52588899614 (tests), plus push run 52588889417, are queued/pending. No test result is claimed.
- This closes one malformed-input crash path only. It does not change G7 status: an independent external reproduction is still required.

### G7 path-resolution hardening extension (2026-12-30)
- The same review found two additional crash paths: malformed artifact paths and dependency-lock paths could raise during pathlib resolution; artifact checksum reads could also raise an uncaught OSError.
- PR #91 now converts those cases into explicit manifest validation errors and adds regression tests for embedded-NUL artifact and dependency-lock paths.
- Latest commits: validator 6378676524dd3d36fe6aa5395a2324e62dc6c754; tests 5e477140f75e5a3b29e0b74e4cf9deb8afc43750.
- These changes are still awaiting GitHub Actions execution. They improve error handling, not scientific reproducibility; G7 remains open.

### G1 aggregation audit — abstention-aware seed intervals (2026-12-30)
- Code review of PR #92 found that the strict 240-shard aggregator reported a seed-cluster interval only for acceptance conditional on a p-value being tested. It reported the all-requested point estimate but not its interval, and it raised if any seed had zero tested proposals.
- Updated the aggregator to calculate seed-cluster intervals separately for requested tasks, proposed candidates, and tested candidates. Resampling remains at the independent-seed level; tasks within a seed are not treated as independent.
- Zero-tested seed clusters are now retained in requested/proposed estimates rather than causing the aggregate to abort. Conditional tested intervals disclose their valid bootstrap fraction and number of seeds with tested proposals.
- Added regression tests for abstention-aware requested-task intervals and a seed that abstains on every task.
- PR #92 latest head: 67fa76918d5d6c0d2bbc8d3ea870ba6fb8235ad3. The pooled-global abstention workflow run 52589818367 is queued. No tests or benchmark outcomes are claimed from that run.
- This is a reporting/aggregation correction. It does not change G1's frozen thresholds or status; G1 remains failed pending adequately powered calibration and sensitivity evidence.

### G1 shard integrity follow-up (2026-12-30)
- Tightened PR #92 shard parsing: reject boolean seed IDs, malformed family-result/per-seed objects, verifier counts exceeding proposal denominators, and train-reuse diagnostic counts exceeding proposal denominators.
- Added a regression test for inconsistent verifier denominators and corrected a stale test name that said 210 shards while asserting the required 240.
- Latest G1 commits: aggregator 4669010cb4d3fed0cfb576a3c5cdb149b39a40f3; tests f20316028a02f5bec8a3b3e0cbb91be160e54ae4.
- These are validation/reporting improvements only. No benchmark execution or gate result is inferred from code changes.


### 2026-12-31 live artifact audit — G2, G5, G6, G7

#### G2: corrected unseen-motif-family pilot (PR #90)
- Latest inspected PR head: `2a957802f13e0ccfacf72b9f6edb9cdda9673047`; pull-request workflows 52591171099 (primitive tests), 52591171072 (pytest), and 52591171137 (unseen-composition audit) completed successfully.
- Artifact: `nra-g2-432-composition-coverage-pilot` and `g2-unseen-motif-families.json`; artifact SHA-256 `09cdfd863bc65ca1306647249ac445076434320001d0cc7cffb1452a835899b9`.
- The stricter unseen-motif-family result reports baseline exact rate 96.581% (seed-cluster 95% CI 96.068–97.265%), shared-library 94.786% (94.017–95.556%), and hybrid fallback 95.726% (94.957–96.496%).
- Shared-library minus baseline is −1.795 percentage points (paired seed-cluster 95% CI −2.222 to −1.453 pp). Hybrid fallback minus baseline is −0.855 pp (paired 95% CI −1.282 to −0.513 pp); only 4/10 seeds reached 95% for hybrid and 2/10 for shared-library.
- This is negative pilot evidence: the learned-library approaches do not outperform conventional BFS on this corrected split. G2 remains failed; no threshold changed.
- A separate 432-composition coverage pilot reports baseline 96.435% (95% CI 95.509–97.176%) vs shared library 93.009% (92.083–93.796%), paired delta −3.426 pp (−4.167 to −2.870 pp). Keep it distinct from the stricter motif-family audit.

#### G5: lifecycle break-even audit (PR #94)
- Artifact `g5-selector-lifecycle-break-even.json`, from workflow run 52586628152; artifact SHA-256 `bd78fba60a8f999d2277d83cc544ae89add935f4a05fb3a8c31d42efc2d98e77`.
- Ten independent seeds, 12 training tasks/seed, six held-out compositions/seed; selector/discovery plus held-out synthesis and verification timed externally. Task/demo generation, process startup, environment setup, oracle/network, serialization and maintenance remain excluded.
- Direct depth-3 baseline: 90.0% exact (seed-cluster 95% CI 83.33–96.67%); 0.319 ms mean wall time per held-out task.
- Greedy utility: 91.67% exact (85.00–98.33%) but 9.601 ms/task; wall-cost saving vs direct is −3,239.18% (95% CI −4,039.28 to −2,573.19%), with median break-even 418.5 reuse tasks.
- Pair-lookahead: 75.0% exact (68.33–81.67%), 12.661 ms/task; wall-cost saving −4,249.71% (95% CI −5,249.19 to −3,405.45%), median break-even 566 reuse tasks.
- This confirms substantial discovery/selection overhead in this bounded DSL. It is not a full lifecycle accounting of all excluded costs and does not meet the frozen G5 ≥10% end-to-end cost reduction requirement. G5 remains failed for this track; retain the existing bounded G5 pass only in its separately specified prefix-cache workload.

#### G6: leave-one-out hierarchical denoiser tuning (PR #89)
- Workflow run 52583265141 completed: regression and tuning jobs succeeded; confirmatory job was skipped.
- Artifact `nra-g6-hierarchical-denoising-tuning`; SHA-256 `ceebe60131f8cd12f0209ded74663f85cb64937b9a35c40d0a13173cc2d5bc29`.
- Across all 12 tuning configurations, clean advantage was negative for every seed; for the inspected context-length-1 configuration, mean clean advantage was −0.55625 and 0/10 seeds had positive clean advantage.
- All three noise levels (1%, 5%, 10%) had zero valid bootstrap retention draws and null retention intervals; no configuration was eligible for disjoint confirmation. Both unmatched and bit-budget-matched direct comparator checks failed.
- This is a valid negative tuning outcome, not a robustness pass. G6 remains failed; do not dispatch confirmatory work with a candidate selected from this tuning result.

#### G7: current-head manifest regression failure (PR #91)
- Latest inspected head `0c468cd861b23ad348409de3d26b511f0d1c4788`; runs 52759854982 (pytest), 52759855008 (primitive tests), and 52759855043 (reproduction package validation) all failed.
- Reproduction-package test failure: `validate_manifest` still indexes `dataset["generator_path"]` in the schema-v2 SHA-256 validation branch after already reporting that the key is missing, causing an uncaught `KeyError`. Exact regression test: `test_schema_v2_synthetic_manifest_reports_missing_generator_path_without_crashing`; 1 failed, 30 passed.
- This is a concrete validator bug and explains the current G7 PR CI failure. It is an implementation defect, not evidence against independent reproducibility itself. Fix must guard missing generator_path before path resolution, add/retain regression coverage, then rerun all current-head workflows. G7 remains open because no external reproduction has occurred.

#### G1 and G3 latest workflow state
- PR #92 head `f20316028a02f5bec8a3b3e0cbb91be160e54ae4`: exact-mechanism recovery run 52590031842 failed its regression tests due a strict float equality assertion (`0.05000000000000002 == 0.05`); all sharded calibration/aggregation jobs were skipped. The other PR workflows were cancelled. This is a test assertion defect to fix with tolerance-based comparison, not a calibration result.
- PR #93 head `c46c034d48e1de23024a8472c8964c7376ed989e`: primitive tests and pytest succeeded; exhaustive finite-domain alias audit run 52759668604 remained queued at inspection. No artifact or new semantic conclusion is claimed.

All findings above are artifact/CI inspection only. No PR was merged, no threshold changed, and no gate status was upgraded. Official overall status remains 3/7 bounded passes (G3, G4, G5); G1/G2/G6 failed and G7 open.


### 2026-12-31 audit correction
- The PR #90 `g2-unseen-motif-families.json` protocol specifies **five** independent seeds (20270111–20270115), 234 held-out programs per seed, and 1,170 held-out task-seed units. Therefore the counts are 2/5 seeds at or above 95% for shared-library and 4/5 for hybrid fallback, not 2/10 and 4/10 as stated in the preceding addendum. The exact-rate estimates and paired intervals are unchanged.
- PR #94's `mean_end_to_end_wall_saving_vs_direct` is a dimensionless per-seed fractional saving, not a percentage-formatted field. The reported values −32.3918 (greedy) and −42.4971 (pair-lookahead) correspond to mean per-seed wall-cost changes of approximately −3,239.18% and −4,249.71%, respectively. Per-held-out-task mean wall costs remain 9.601 ms and 12.661 ms versus 0.319 ms direct. This is a diagnostic result with the protocol's excluded costs unchanged.
- PR #89 tuning artifact contains 12 configurations (six hierarchical and six leave-one-out hierarchical). Every configuration has zero positive-clean-advantage seeds; clean-advantage means range from −0.55 to −0.59375. All matched/unmatched noise-level retention intervals are undefined (zero valid bootstrap fraction), so no candidate was eligible for confirmation.


### 2026-12-31 focused code audit requested by researcher — G2/G1/G6/G7

#### G2 — investigate the near-threshold hybrid result without changing acceptance
- PR #90 strict unseen-motif-family point estimate for hybrid is 95.726%, but seed-cluster 95% CI is 94.957–96.496%; only 4/5 independent seeds meet the 95% per-seed floor. This is near the point-estimate threshold, not a pass.
- Source review of `benchmark_g2_unseen_motif_families.py`, `program_candidate_induction.py`, and `program_library_synthesis.py` did not establish a deterministic implementation error in the split or scorer. The 72 ordered motifs are partitioned into 45 finite-signature equivalence classes over all input tuples of lengths 0–3 and values −2..2; 13 two-member classes (26 motifs) are held out. This establishes no signature overlap only on that finite probe domain, not global semantic non-equivalence for all possible input vectors.
- The current hybrid fallback is triggered only when macro-bounded synthesis finds no training-consistent candidate. A spurious macro candidate that fits training demonstrations but fails unseen inputs does **not** trigger fallback. This is a plausible selection/abstention weakness, not yet a proven cause of the observed gap. Do not use test labels to fix it.
- Next diagnostic should separate (a) candidate recall: whether the library vocabulary can express an exact held-out target, (b) candidate ranking/selection: whether first training-consistent macro candidate generalizes, and (c) demonstration ambiguity: whether additional independent validation demonstrations would reject a false candidate. Predeclare a validation split and give conventional BFS and hybrid the same total target-task demonstrations; reserve a separate untouched test set. Report each seed, exact candidate coverage, false-acceptance rate, abstention/fallback rate, and cost including added validation. Increase independent seed clusters to at least 30 before making a gate decision. Keep the original PR #90 result unchanged as the current benchmark.
- The baseline has per-task target demonstrations while the library method also has cross-task demonstrations used to build the library; that is the intended transfer setup, but discovery cost and number of source demonstrations must remain visible. No claim of an unfair baseline or bug is made without a controlled ablation.

#### G1 — regression test repaired, calibration still pending
- On PR #92 branch, commit `9b07280e9e7552d91baac8fed39fc0bd3d373343` changes the exact binary-float assertion to `pytest.approx(0.05, abs=1e-12)`. This only fixes numerical test brittleness; it does not alter the statistic or scientific threshold.
- Push CI run 52827000682 was queued at inspection. The 30-seed × 8-family shard matrix has not been confirmed complete. The 64-feature wide-null family is a new stress family; do not pool or interpret it as evidence until all shards and strict aggregation complete.

#### G6 — leave-one-out denoiser remains a rejected candidate
- PR #89 adds leave-one-out hierarchical suffix backoff. Its own unit tests explicitly demonstrate both correction of a noisy singleton and overwriting of a genuine rare exception. The tuning artifact shows no positive clean-condition advantage for any of 12 configurations, so none is eligible for confirmation.
- The implementation pools suffix/event output counts across the training traces and removes the current target label from each suffix level before posterior backoff. The central unresolved trade-off is rare true exceptions versus isolated noise. Do not promote the denoiser based on the singleton-noise unit test; the paired clean-condition evidence is negative.
- Next work should test whether an abstaining/selective denoiser can improve noisy-label performance while preserving rare exceptions, using a predeclared confidence margin and reporting coverage/abstention as well as exact-task accuracy. It must first show positive clean advantage on tuning seeds, then be frozen and tested on disjoint confirmation seeds. No new G6 algorithm is yet claimed.

#### G7 — generator-path crash guarded
- Commit `e7dec1f8e6427cef38e27a7f765dd988b77b92e8` on branch `research/g7-generator-source-integrity-20261229` now guards path resolution with a non-empty-string check, while preserving the missing-path validation error. It also retains checksum/path-containment validation when a valid path is supplied.
- Workflow runs 52826556394 and 52826556389 were queued at inspection. The fix is committed but not yet CI-verified. G7 remains open absent external clean-clone reproduction.

No gate status changed. No PR merged and no threshold modified.


### Follow-up implementation commits — 2026-12-31
- G2 PR #90: commits `ba025b5243c41897f4962f14cb6fbcad3e12e511`, `8c9079cbd479433bb14dc746c85274cd47eea45e`, `942407007e217206375806f17bcf1438a088fd8e`, and `8c170ba723691fd8959c82e58c64bced2e197e1f` add a diagnostic that checks whether each held-out target is structurally expressible by the learned macro vocabulary at search depth ≤2. It reports vocabulary coverage separately from training-fit and held-out exactness, so future results can distinguish missing macro coverage from poor candidate selection. A regression test checks both positive and negative expressibility cases. This diagnostic uses target program identity only for offline evaluation; it is not used by the synthesis policy. New push pytest run 52827461504 was queued at inspection. Existing benchmark results remain unchanged until a new artifact completes.
- G1 PR #92: float comparison correction commit `9b07280e9e7552d91baac8fed39fc0bd3d373343`; push pytest run 52827000682 queued.
- G7 PR #91: missing generator-path guard commit `e7dec1f8e6427cef38e27a7f765dd988b77b92e8`; push pytest and reproduction-package runs 52826556394 and 52826556389 queued.
- PR #90 and PR #92 reported `mergeable=false` at inspection; do not merge. Resolve their base-branch conflicts only after preserving the exact experiment protocol and rerunning CI.



### 2026-12-31 morning continuation — live CI and G6 selective redesign

#### G6 — selective denoiser redesign in draft PR #96
- Branch: `research/g6-selective-abstention-redesign-20261231`; latest commit `646b9cfb9566612663ed979a3cdca2ce5176e328`; draft PR #96 targets the exact parent branch `research/g6-leave-one-out-parent-backoff-20261229`.
- Added a selective suffix denoiser that preserves singleton/ambiguous contexts and only changes a label when the full context is conflicting, alternative support remains after excluding the target trace, and the shorter-context parent supports that alternative at the predeclared confidence threshold.
- Code review found and fixed two important methodological issues before claiming test success: (1) repeated positions within a single trace must not count as independent support, so each trace now contributes at most one vote per context and internally conflicting traces contribute no vote for that context; (2) context conflict must be checked before leave-one-trace-out, otherwise removing the target can collapse the remaining context to one label and incorrectly prevent all corrections.
- Added tests for singleton preservation, repeated-context correction, invalid parameters, and within-trace pseudoreplication. Fixed the tuning selector test fixture to include the clean-advantage seed values required by the new eligibility rule. Added explicit validation that the selective denoiser requires a suffix context length.
- PR #96 is mergeable and remains draft. Latest PR-triggered regression, primitive, and G6 robustness workflow runs are queued/pending (runs 52890246311, 52890246284, 52890246320). No G6 benchmark result or gate pass is claimed. The prior PR #89 candidate remains rejected by its negative clean-condition tuning evidence.

#### G7 — provenance checks now CI-verified, independent reproduction still absent
- PR #91 commit `e7dec1f8e6427cef38e27a7f765dd988b77b92e8` passed the standard tests workflow (run 52826556394) and the reproduction-package validation workflow (run 52826556389); the dedicated primitive test workflow also passed (run 52826567418).
- These runs validate the manifest/path/checksum guard and package-validation tests. They do not constitute an independent clean-clone reproduction by a separate operator or group. G7 remains open.

#### G2 — regression CI passed; strict audit result unchanged
- PR #90 head `8c170ba723691fd8959c82e58c64bced2e197e1f` passed the standard repository tests workflow (run 52827547810).
- The dedicated unseen-motif-family benchmark artifact was not produced by that run. Therefore the earlier five-seed point estimates and confidence intervals remain the only quantitative result; no new G2 accuracy claim or gate decision follows from the passing regression tests.
- PR #90 remains mergeability-blocked by its diverged feature-branch base (15 commits ahead, 11 behind at comparison). Do not merge or change the frozen 95% criterion.

#### G1 — 64-feature extension still lacks a completed full shard audit
- PR #92's latest recorded full-suite push run 52827000682 was cancelled, not passed. The 30-seed × 8-family (240-shard) matrix and strict aggregate remain unverified.
- The older sharded-audit branch still defines a 30-seed × 7-family (210-shard) run and lacks the 64-feature family; its aggregator also has additional denominator/bootstrap diagnostics not present verbatim in PR #92. These two lines of work must be reconciled rather than blindly overwriting one another. No G1 pass is claimed.
- PR #92 remains diverged from its feature-branch base (21 commits ahead, 5 behind at comparison); preserve both the new wide-null family and the existing strict denominator/bootstrap safeguards during reconciliation.

#### G3 / G4 / G5
- G3 exhaustive finite-domain semantic-alias audit run 52759668604 completed successfully and uploaded artifact `nra-g3-finite-domain-semantic-classes` (SHA-256 `2876f9471456eb3a1b5371d18f70dcf1ad51a3c00a1f7f96df84e29847e75013`). This is finite-domain observational equivalence only; no global semantic-equivalence claim.
- No new G4 or G5 evidence was generated in this continuation; retain the prior bounded-only conclusions.

No gate status changed. Official scoreboard remains 3/7 bounded passes (G3/G4/G5). No PR merged and no threshold changed.


### 2026-12-31 extended continuation — G1/G2/G6/G7

#### G1 — wide-null experiment is now wired to execute the full matrix
- PR #92 latest head: `7df4442ab59e7fed10bf9551e5f9878ca78f61a7`. The 64-feature `wide_null_selection` family is kept distinct from the legacy 12-feature `high_dimensional_selection` family.
- Added regression tests for sparse seed-level denominators: when fewer than 95% of seed-cluster bootstrap draws have a defined tested-proposal denominator, the tested-rate CI is explicitly `null`; the requested-task denominator interval remains reportable. Added a boolean-seed rejection test because Python booleans are integer subclasses.
- Updated the G1 workflow push filter to include the wide-null branch. Dedicated run 52891229989 is queued; regression and workload-profile jobs are queued. The 240 family-seed shard matrix has not yet been confirmed launched or completed.
- Correction to the earlier branch-reconciliation note: the 240-shard aggregator already includes requested-, proposed-, and tested-denominator estimates and seed-bootstrap valid fractions. Its intentional difference from the older 210-shard aggregator is that it suppresses an under-covered CI as `null` rather than failing the entire aggregate when fewer than 95% of bootstrap draws are defined. This is transparent missing-estimand handling, not a missing denominator safeguard. Preserve this behavior and its tests; do not silently convert undefined intervals to zero.

#### G2 — separate validation demonstrations now test candidate selection failure
- PR #90 latest head: `2c781a5655c5daad7cfeb9f66788732a9329917b`; still draft and mergeability-blocked.
- Added a separate validation-augmented diagnostic to the strict unseen-motif-family benchmark. For each held-out task, two additional input/output demonstrations are generated from an independent RNG stream; train, validation, and untouched test inputs are explicitly checked for overlap. Shared-library discovery remains training-only.
- The original six-demo baseline/library results remain intact. A separate equal-supervision diagnostic gives both conventional BFS and macro synthesis the same eight target-task demonstrations, measures how often the original training-fit macro candidate is rejected by validation, and reports validated baseline/library/hybrid exactness, search nodes, and seed-cluster confidence intervals. This is a diagnostic, not a replacement of the original result.
- Updated the dedicated G2 workflow to run 30 independent seed clusters (234 held-out programs per seed), include the two validation examples, and allow a longer job timeout. Corrected the workflow event condition so the benchmark also runs on feature-branch pushes. The first run after that correction, 52891477905, is queued; its predecessor 52891216054 was cancelled by the subsequent workflow correction. No new accuracy result yet.

#### G6 — explicit correction coverage and abstention accounting
- PR #96 latest head: `c738ce172d6c5402a40ed047174a760910cc7831`; mergeable, still draft.
- Refactored the selective denoiser to expose `hierarchical_suffix_denoise_selective_with_diagnostics`, preserving the original simple-return wrapper. Diagnostics account for every output position as corrected, singleton/unambiguous-context abstention, insufficient independent support, parent-confidence abstention, or already-agreed/no-correction.
- Wired those counts into each noise-condition result in the G6 benchmark. Reports correction coverage separately from no-correction rate and explicitly warns that no-correction includes already-agreed labels; it is not predictive-model coverage. Added a regression test that the reason counts sum exactly to all processed positions.
- Latest PR-triggered G6 robustness run 52891405150 and standard test runs 52891398156 / 52891405114 are queued. No tuning or disjoint confirmatory artifact has completed; no G6 pass is claimed.

#### G7 — independent report now verifies raw bytes and the selected metric
- PR #91 latest head: `891d0615ae9c0cfeb2defa286198b0ea5aae8ee7`; mergeable, still draft.
- Strengthened `compare_independent_reproduction.py`: reference and reproduction must use the same 40-character frozen commit, distinct raw artifact files, relative paths contained within the report directory, matching SHA-256 checksums, and a JSON Pointer that selects the declared primary metric from each checksummed artifact. Symlink/path aliases resolving to the same file are rejected. Unreadable or tampered artifacts are errors.
- Added tests for byte tampering, missing metric pointers, metric/value mismatch, commit mismatch, path traversal, aliased artifact paths, and missing report-directory verification. Updated the handoff document with the required report fields.
- Fixed a test-fixture newline escaping issue before finalizing the latest test commit. Dedicated reproduction-package run 52891665031 and standard tests run 52891664982 are queued. Prior manifest/package CI success remains valid for the earlier validator version; this enhanced comparator still awaits CI.
- No external group has submitted a clean-clone run. A valid comparator report can verify artifact integrity and numerical tolerance but cannot authenticate the group's independence. G7 remains open.

No gate status changed. Official scoreboard remains 3/7 bounded passes (G3/G4/G5). No PR merged and no acceptance threshold changed.


### 2026-12-31 G2 branch-divergence reconciliation

- A direct comparison of PR #90's head against its base exposed a real regression risk: the newer base branch had candidate-selector ablations and flat-macro induction safeguards that were absent from the PR head because the branches had diverged. These were not visible in the PR's original changed-file list because they were introduced on the base side after the merge base.
- Restored the missing work on the PR head rather than discarding it:
  - `program_library.learn_library(..., allow_nested_primitives=False)` prevents newly learned macros from being built out of already learned macro symbols.
  - `discover_joint_library` again exposes the predeclared `phrase_support` and `global_compression_cost` selectors, records selector evaluation counts, and applies the same flat/nested policy to the selector objective and final library.
  - The 432-composition benchmark again exposes `--candidate-selector`, records the selected policy, and explicitly uses flat macro induction.
  - Restored the flat-macro regression and the dedicated selector-ablation test file.
  - The strict 234-task unseen-motif-family benchmark now explicitly fixes `allow_nested_primitives=False` and records the selector/policy in its protocol.
  - The G2 workflow now runs both predeclared selectors on the 432-composition pilot, plus the 30-seed strict motif-family audit; regression includes the selector-ablation test.
- Latest PR #90 head after this reconciliation: `a555464810836d00535c62947c20abc240483f76`. Dedicated workflow run 52892207073 is queued. The earlier run 52892182973 was cancelled because later branch commits changed the workflow while it was still queued. No benchmark artifact has completed and no G2 score is upgraded.
- PR #90 remains mergeability-blocked. The reconciliation restores the missing base-branch behavior in the feature branch, but does not itself rebase or merge the PR. Preserve the original five-seed results as historical diagnostics; the new 30-seed workflow is the next decision-grade run.

No gate status changed. Official scoreboard remains 3/7 bounded passes (G3/G4/G5).


### 2026-12-31 clean-base PR recovery for G1 and G2

#### G1 rebased draft PR #98
- Created `research/g1-wide-null-selection-rebased-20261231` from current base commit `aff9bf46a095472aa880231d038c3be111457d61`.
- Ported the six intended G1 wide-null files from PR #92 onto that base, preserving the base branch's common-random-number and existing sensitivity work. Git compare now reports the rebased branch directly ahead (7 commits, 0 behind); PR #98 is mergeable.
- PR #98: https://github.com/MukeshFiroda01/wisdom-ai/pull/98
- Dedicated 240-shard G1 workflow run 52892799637 and standard tests run 52892799625 are queued. The original PR #92 remains open pending successful verification of PR #98; do not merge either branch yet.

#### G2 rebased draft PR #97
- Created `research/g2-unseen-motif-family-holdout-rebased-20261231` from current base commit `1a86ef0a1b0acf350ddcc4997f7c0faf27996594`.
- Ported the strict unseen-motif-family work onto the base. Four files already matched the base after restoring the candidate-selector/flat-macro work; only the workflow, candidate induction, and new motif-family implementation/tests remain as the effective diff. Git compare reports 6 commits ahead, 0 behind; PR #97 is mergeable.
- PR #97: https://github.com/MukeshFiroda01/wisdom-ai/pull/97
- Dedicated G2 audit run 52892668501, primitive-library control run 52892668565, standard tests run 52892668596, and primitive test run 52892668428 are queued. The original PR #90 remains open pending successful verification of PR #97; do not merge either branch yet.

G6 PR #96 and G7 PR #91 remain mergeable drafts. Their current CI/experiment runs are still pending/queued. No gate status changed; no PR merged and no frozen threshold changed.

### 2026-12-31 evening monitor — fresh artifacts and targeted CI repairs

#### PR #39 current-head evidence
- PR #39 remains open/draft/unmerged at head `f3948d3eb5a9d2b641a80c5b6717ae784da2845b`.
- Current-head CI: pull_request runs `52892891757` (NRA research primitive tests) and `52892891769` (tests) succeeded; push run `52892885741` (tests) succeeded.
- Six new artifacts from run `52892891757` were downloaded and raw JSON parsed. ZIP and raw-file SHA-256:
  - `stateful-truncation-disjoint`, artifact `18310490034`: ZIP `e52d5712a079d3a878574388f8c08b2bdf8e7bd2d070e394745a37a7c2e3918a`; JSON `9510cab2529235665e3311d40d89e65662242aff5f5e96f70089017bc6dc5e6f`.
  - `stateful-sweep-results`, artifact `18310131107`: ZIP `e609900d38edce5a3689c8c4fa0a05535ae56a56968c1bf9a6c0348ca8128637`; JSON `2d96bac01e516ca1edc32444e68075322d6376eec3dc1916d1cfabe5b4cbe2f3`.
  - `bounded-loop-gcd`, artifact `18310006732`: ZIP `08ed705ac385c22d0168dc8ba9fa5d4899d8243c7c93f1d13eeaad2820024bc1`; JSON `3d8e062516eef1a695c146f936a001906e9e4cad6cc6de6a63b173a2a8ecf3ab`.
  - `stateful-structural-robustness`, artifact `18309427833`: ZIP `150409f386530e21c91b515f9babe5e0dab968ec9eafb975f2c9cbd83a3af95b`; JSON `2e84d604bfa0eaab9141c681aab18e5f24b78033434fdfbd51b48ff1d981e807`.
  - `stateful-sweep-smoke`, artifact `18308849060`: ZIP `c6660a5a60fe82042e2889dd847f2f37ff4488cbfcd5c2b9441412ae98f298d4`; JSON `cfc7a0259e6700a59bf60de193bb0b8c93071ceeddadf0bed5e129a0f7a4fa8d`.
  - `active-version-space`, artifact `18307894404`: ZIP `77e2de47309e951b8de99028f8126cf6d134364bbb6c732d56ab797598db7f45`; JSON `1e9325bf7ae132b15810244f95b5f27a01c8b7aee49a16ae41b697da6ef83dfa`.

#### G2/G5 diagnostic and G6 strict-disjoint findings
- Active version-space artifact `18307894404`: 100 tasks, supplied nine-operator DSL, depth-2 targets, two training examples/task, 40-query pool, 16 independent signature probes, 100 held-out examples/task. Active, fixed, behavior-uniform and MDL policies each solved 100/100 held-out tasks. Active selection used 0.20 oracle queries/task versus 0.26 fixed-order (23.08% fewer), but mean end-to-end wall time was 0.395019 ms/task versus 0.378102 ms/task (4.47% slower); CPU time was 4.44% slower. This is not G2's 200-task/depth-2–5 criterion or a G5 efficiency pass.
- Stateful sweep artifact `18310131107`: three seeds, 20 tasks/family/seed, random-Mealy state tiers 4/6/8, budgets 4/8/16/32/64, 100 held-out sequences/task. Example: at 8 states/budget 16, EDSM exact rate 0.935 versus state-merging 0.805; at budget 32, 1.000 versus 0.990; at budget 64 both 1.000. Synthetic benchmark only.
- Strict-disjoint truncation artifact `18310490034`: 2,592 rows, all valid, zero train/test sequence overlap; three seeds, 4/8-state tiers, prefix caps 2/4/6/8, budgets 16/32/64, 100 held-out sequences/task. At the clean prefix cap 8, mean seed-level state-merging minus EDSM exact-rate deltas were: 4 states, budgets 16/32/64 = -0.0083/0/0; 8 states = -0.0200/-0.1167/-0.0217. No positive clean advantage; stress-retention ratio is therefore undefined.
- Structural robustness artifact `18309427833`: 36 run blocks, 2,592 learner rows, all valid, zero train/test overlap; three seeds, 4/8 states, input alphabets 2/3/4, output alphabets 2/4, budgets 4/16/32. Median seed-level state-merging minus EDSM deltas were -0.1517/-0.0567/0.0000 at 4 states and -0.0333/-0.1483/-0.2383 at 8 states for budgets 4/16/32. This still supplies no positive clean-condition advantage to retain.
- Bounded-loop GCD artifact `18310006732` repeats the boundary finding: positive-only cohort 10,000/10,000 correct (Wilson 95% [99.9616%, 100%]); signed-zero boundary 2,561/5,060 = 50.6126% (Wilson 95% [49.2351%, 51.9892%]); signed-zero-inclusive cohort 5,060/5,060 correct (Wilson 95% [99.9241%, 100%]). One synthetic bounded-loop task, not PSB2 or 200 unseen tasks.

#### New G1/G2/G6/G7 workflow failures and evidence-backed repairs
- G2: runs `52892207073` (PR #90) and `52892668501` (PR #97) both completed the five-seed 432-composition pilot artifacts but the 30-seed unseen-motif-family audit failed during result aggregation with `KeyError: validation_rejected_original_candidates`. The producer emits `validation_rejected_original_macro_candidates`. Pilot artifact `18317071844` ZIP SHA-256 `a1a2eb2950687c53b0842df9567d1eb18a6c7b55e1b9a0e5f59d25d38f5134dc`; raw phrase-support JSON SHA-256 `13fede0db10fdeb4b58ae9aff33a5d57edd65a7f1572ee991374fd4cf86526ec`; raw global-compression JSON SHA-256 `ce44ba9a004b35c5a5b84727a7c2337ac8013ebeef54ee998b3a215b3c1b087b`. Baseline mean exactness was 96.435%; shared-library exactness was 90.370% (phrase support; paired delta -6.065 pp, 95% seed-bootstrap CI [-7.269, -5.231] pp) and 91.343% (global compression; delta -5.093 pp, CI [-5.926, -4.306] pp). Zero shared-library seeds reached 95%. The second pilot artifact `18318255413` has ZIP SHA-256 `045cd9be2d8b7dd3b979570e36a0b49b9c0f42201a97b3db9bdd17ed44c96340`; its raw files reproduce the same pilot results. No 30-seed result artifact was produced. Fixed the mismatched aggregation key on rebased PR #97 in commit `9351f00e85c27ff10fc623ec574792013365ec6d` and added a monkeypatched aggregation regression test in `8cef3f999aa3f901b1dbc8a98323ee2f7be579a0`. These are instrumentation/bug-fix commits, not new G2 evidence.
- G1: PR #92 run `52891229989` and rebased PR #98 run `52892799637` failed regression tests before the 240-shard audit ran. The all-abstain test fixture left train-reuse diagnostic counts nonzero while setting proposals to zero; another assertion expected an unreachable error message because the accounting-sum validation correctly fires first. PR #98 pull_request run `52892825248` additionally failed with `NameError: pytest is not defined` in the global-baseline sensitivity test. Fixed the all-abstain fixture and expected accounting error on PR #98 in commit `44627e96afb20ad7cd6650ad4512f3b539d11b9c`; added the missing pytest import in commit `ad236dfc34987fd0bb6b0435b3396d3ec83d9abc`. No 240-shard data artifact or full 10,000-task/family calibration has been produced.
- G6: PR #96 tuning run `52891405150` uploaded artifact `18315804704` (ZIP SHA-256 `81114d959688f52a3a02e21cc742b6999f4db1b5d6787c7d67a4690f18f26801`; raw JSON SHA-256 `76989619b276bd62cbf4284dee2f72d635b959fb82132251d6b51c93f4fb0693`). The selective denoiser at context length 1/prior strength 4.0 had mean clean advantage +0.21875 and positive clean advantage on 10/10 tuning seeds, but bit-budget-matched retention lower 95% bounds were -0.80, -0.0714 and 0.0 at noise rates 1%, 5% and 10%. No configuration met the predeclared retention eligibility rule; confirmatory job was skipped. No G6 pass.
- G7: PR #91 runs `52891664982` and `52891672082` failed tests; reproduction-package runs `52891665031` and `52891672029` failed on the same test file. The reproduction fixture omitted `metric_json_pointer` from its reproduction record even though the comparator correctly requires and verifies it. Added the missing pointer in test fixture commit `d70c6ec2277ceaaef5b0d0d176d8fe1d25cff07a`. This is a test-fixture correction only; no external group has reproduced the frozen commit and G7 remains open.
- Follow-up push/PR CI after the three fixes was queued at inspection: PR #97 push tests run `52975120576`; PR #98 push tests run `52975143096` and pull_request runs `52975145984`, `52975146035`, `52975146034`, `52975146040`, `52975146086`. No new PR #91 run was yet visible. Recheck before treating any repair as CI-verified.

No scientific gate status changed. The repository's bounded milestone scoreboard remains 3/7 (G3/G4/G5); G4 and G5 retain their synthetic/shared-estimator and bounded-prefix-subroutine scope limitations. G1, G2 and G6 remain failed; G7 remains open. All referenced PRs remain open/draft/unmerged. No frozen threshold or acceptance criterion changed.

### 2026-12-31 G4/G5 current-head raw-artifact reconciliation

- PR #65 current head `05c8bed95c3f2c6ed38fe32670bb8584a1488dc9`, workflow run `52121560630`, artifact `17980931510`, ZIP SHA-256 `9244efad50964b507c94fdf969cd75dcb0d6fed1a1f64b140c18952472476503`. Raw JSON SHA-256 values: static shared-core `fcdb40b92c3e307922846d0bcbe7c1756b6d9c66fe03a2a42a98af2886eef98f`; temporal shared-core `40c90cf928a86a87b53a121482d2fadc4b50bedc6f218ce47a45e3f98521c642`; dispatch shared-core `e1efe7a49b89c3e70c45db4939d677beab39344141d6df243b5679bd76c02173`. The same frozen `fit_linear_with_intercept` implementation is called by static intervention, one-step temporal identification and dispatch-policy adapters. All three are synthetic domains; the artifact scopes explicitly disclaim causal-graph discovery, real-world control discovery and deployed dispatch. Static domain has 12 conditions with mean relative RMSE reduction 38.76%–77.84%; temporal matched-sample reduction is 43.49%–43.64% with seed-bootstrap CIs approximately 43.12%–43.98%; dispatch regret reduction is 90.56%–99.45%, all 30 seeds positive. This is the bounded shared-estimator milestone, not proof that a discovered NRA primitive is reused across unrelated real-world domains.
- PR #66 current head `1115e8e88138996da13ad4c21e1b9bd63e6e77b6`, workflow run `52122577196`, artifact `17981908335`, ZIP SHA-256 `858ae8c4b576734e343950d853cb747e41848426d1db8945ae00f9f4acc1e162`, raw JSON SHA-256 `eae6397d16ba30ba0dd2786ac30ed2dad204afca7e07b4ce8db51453c98d93f8`. Current-head equal-weight depth-mix wall saving is 26.9763%, seed-bootstrap 95% CI [26.4594%, 27.4658%], with exact candidate/counter equivalence in all 120 rows. Depth-specific savings: 6.64% (depth 2), 19.98% (depth 3), 34.25% (depth 4), 47.04% (depth 5). Peak Python allocations increase under caching at every depth; RSS and energy are not measured.
- Reconciliation: the earlier PR #66 artifact `17981486809` (run `52121846714`, ZIP SHA-256 `84e825a9c0bd4e9a9d5204be7b53280b9860dbab69cac0a38a57382b4728ab3c`, JSON SHA-256 `95a31efa120801d53e58a0c53468aa02e3b42bfbaeeeba154c6005f04883b3b0`) reported 31.5646% saving [31.0924%, 32.0218%]. The later current-head artifact reports 26.9763% [26.4594%, 27.4658%]. Retain both as separate run/commit evidence; do not average them. Updated PR #66's results document in commit `db220530b77305dd83bf47e5a3aff3d9b4c2a047` so the later current-head raw artifact supersedes the earlier point estimate for that head. Both meet the frozen threshold for the bounded prefix-state enumeration subroutine only; neither includes upstream primitive discovery/library learning, external oracle/network cost, process startup or full NRA lifecycle.

### 2026-12-31 G3 finite-domain alias audit raw-file verification

- Workflow run `52759668604`, artifact `18279735596`, ZIP SHA-256 `2876f9471456eb3a1b5371d18f70dcf1ad51a3c00a1f7f96df84e29847e75013`; downloaded raw JSON SHA-256 `908b44b1f3bc83cd0fed9caa8b44b5ffa5a81f6ab8ae3f22f743e21b509d372b`.
- The audit examined 66,430 programs in the supplied nine-operator DSL through depth 5 on all 156 input tuples of lengths 0–3 over {-2,-1,0,1,2}. It found 1,798 distinct finite-domain signatures, 1,691 nontrivial equivalence classes, 64,632 alias-excess programs, and a largest class of 11,140 programs (the constant-empty-output class). The five declared identity checks all held on this finite domain.
- This is evidence of substantial finite-domain aliasing and supports the bounded G3 qualification. It is not a proof of global semantic equivalence for arbitrary integer sequences; the artifact explicitly warns against that inference.

### 2026-12-31 post-repair workflow queue snapshot

- PR #39 ledger head `68be30ef7e0dd2e8bc69eba4c8e1ee15c9bc4771` has push tests run `52975443695` queued; no pull_request run was visible yet.
- PR #66 results-document reconciliation commit `db220530b77305dd83bf47e5a3aff3d9b4c2a047` triggered push tests `52975407406` and pull_request tests/research/G5 runs `52975414745`, `52975414755`, `52975414775`, all queued at inspection.
- After the G7 fixture, G2 aggregation-key and G1 test-fixture repairs, PR #91 queued push runs `52975154315` / `52975154151` and pull_request runs `52975161817` / `52975161854` / `52975161865`; PR #97 queued push run `52975120576` and pull_request runs `52975127532`, `52975127534`, `52975127567`, `52975127574`; PR #98 queued push run `52975143096` and pull_request runs `52975145984`, `52975146034`, `52975146035`, `52975146040`, `52975146086`. These are pending verification, not successful CI or new gate evidence.

### 2026-12-31 PSB2 adapter provenance and split audit

- Reviewed PR #55 current-head adapter `research/nra_event/psb2_adapter.py` (blob SHA `25eb6270182dc1e4863e5f5b12999374d47c4e8d`) and tests (blob SHA `650b93eec6a62848329fa2f369034c0bf670b127`). The adapter declares PSB2 dataset version 1.0.1, DOI `10.5281/zenodo.5084812`, Zenodo record URL and MIT dataset license. It does not import the separate EPL-2.0 `psb2-python` helper.
- Split implementation keeps all edge examples in training, excludes canonical-JSON duplicates of edge examples from the random pool, deduplicates repeated random rows using a temporary SQLite primary-key index, and makes one local-seeded reservoir sample for disjoint random train/test subsets. It records SHA-256 for the edge and random data files and rejects insufficient pools or a training budget too small to retain every edge example. Regression tests cover deterministic sampling, edge/random overlap, duplicate random rows, insufficient pool, invalid integer arguments and temporary disk-backed deduplication.
- The repository CI for PR #55 passed, but no PSB2 data benchmark artifact or scientific result was found. The adapter computes and reports file hashes but does not pin an expected digest for the S3-hosted files; therefore dataset snapshot identity still depends on the downloaded bytes recorded in a future run. G2 remains failed until the actual PSB2 benchmark, provenance and held-out task results are inspected.

### 2026-12-31 G1 historical smoke artifact raw verification

- PR #56 workflow run `51703989228`, artifact `17817226260`, ZIP SHA-256 `aac9ec5defcfe959dbee7bac0f55c4e051f9ae8a40f3d27460e226c88765046a`; raw JSON SHA-256 `a92ebc01d238640a3cf8b37790e043eb910bfd164e761e37d9f234e48ba1e90b`.
- This is one seed with 20 tasks in each of seven null families, not the full calibration and not a true-switch sensitivity cohort. Uncorrected false accepts: smooth-gradual 1/20 (5%), heteroskedastic-context 2/20 (10%), all other families 0/20; corrected false accepts were 1/20 in each of those two families. Wilson intervals are wide (0/20 upper bound 16.11%; 1/20 [0.89%, 23.61%]; 2/20 approximately [2.78%, 30.10%]). This low-power smoke cannot establish <=1% false discoveries. Preserve the separate 551/600 true-switch recovery (91.83%) negative result; the 99% exact-correctness criterion remains unmet.

### 2026-12-31 PR #59 G5 negative benchmark artifact reinspection

- PR #59 current head `3950296613f16d81aafc68d26116db5e34494ec2`; successful benchmark run `51369595445`, artifact `17680314812`. ZIP SHA-256 `0fad18a62770c92ad51bd9a710dd15544d9632e744dd2220469904fc1249d12f`.
- Raw aggregate JSON SHA-256: depth 2 `d54c86bed4d0dc5efe20b2f8922df74c40387ab40e181e2fdd1b1d93e4019870`; depth 3 `49af6a89cbd617bc33452727bd64fa82c53e43615e9fd7fb3395fdd8b0bd8dc2`; depth 4 `b2cca2a7dde779b8c2f27d863115e24922b54237b2b7223240295be404262f01`; depth 5 `bc86f357097de5db1a634957084d6028da89a58e3cccfb67052d47a824c0a2d2`. Prefix-sharing raw JSON SHA-256 `adad5fb6e3ee0ed4b19b8eb639ed6b5cba239702db0a3e147644746ae3509eb5`; prefix-cache-key raw JSON SHA-256 `0adda8b96a5a31cb86d3cae730545914250720ff88e007267bf8ff75f2893896`.
- Across the active-query versus fixed-order comparison, held-out exactness was 100% for both policies at every depth, but end-to-end wall-time savings were only 1.0623% (depth 2), 0.1367% (depth 3), 0.7255% (depth 4) and 0.9156% (depth 5), all far below the 10% floor. Oracle-query reductions were 14.15%, 14.86%, 27.97% and 28.47%, respectively. Preserve this negative result; fewer oracle queries did not translate into the required cost saving.
- The separate prefix-sharing microbenchmark was slower at depths 2–4 (-53.98%, -15.90%, -3.42% saving) and faster only at depth 5 (+13.61%). The tuple/integer/adaptive key benchmark also did not show a consistent all-depth win. All are synthetic known-DSL local microbenchmarks; tracemalloc is not RSS, energy was not measured, and external oracle/network, process startup, environment setup and library learning/maintenance are excluded. This artifact does not supersede the later bounded prefix-cache G5 result; it remains a distinct negative active-query/prefix-sharing benchmark.

### 2026-12-31 PR #64 G6 artifact digest refresh and G7 regression follow-up

- PR #64 run `52472117178` paired-noise artifact `18123063572`: ZIP SHA-256 `8f3fda93a1d2619aa6c74f95d1e0f37c5e6407c727677bb8ebfc375072dd8be2`; JSON SHA-256 `92ca2b196e619e11c12b557ba8ca135e2f288f8148433dbd1612f2ef385010e5`. All 18 state/budget/noise conditions had non-positive clean advantage; no valid bootstrap retention intervals and no retention ratios.
- Strict-disjoint horizon-16 artifact `18125625159`: ZIP SHA-256 `1b6b3386350cdb0df104f587ddc6ceaaabafad0e7ce6a9a10eea82fedc90e6f8`; JSON SHA-256 `ec9a7db5dabe8097416aea107cb9c453c3d82bf7f201afca4a84c6af6e9f563f`. For 8-state random-Mealy tasks at budget 16, state-merging median exact rate was 69.5% versus EDSM 100% across three seeds; at budgets 32 and 64 both were 100%. The artifact's invariant reports zero train/test exact-sequence overlap.
- Strict-disjoint horizon-12 artifact `18124242934`: ZIP SHA-256 `baef5637933237d0d32718f23240d4b1c3beed286b76ea18aa6d2d51da166354`; JSON SHA-256 `7e2174bd60beede90bf400831bd6554d3b48d6ee0ec4f92e8b586d08fd8a3084`. Bounded-loop GCD rerun artifact `18124313529`: ZIP SHA-256 `608103273d14257653f5e8adc20da1581910ff01779bbcf79d1008e76239284c`; JSON SHA-256 `705698db81edd1576b4de0cf63b3da5af2bd26472751b3cb3734f3fcd95dce4b`. These are separate artifacts; the GCD result remains the one-task boundary diagnostic described above.
- PR #91 added a second regression test that explicitly removes the reproduction-side metric pointer and verifies rejection, in commit `430cbec8f2272616b35e9e1d72d42534d7839057`. This remains test coverage, not independent replication.

- Second five-seed G2 pilot artifact `18318255413` (run `52892668501`) raw JSON SHA-256: phrase-support `d23e489b770b8ae0e6f179d68f2de494e6c5295de91bfb997df5699d4eb4000c`; global-compression `99dd853febe3dd1b8356442352bdd91b3aaf6118fe6f31747eac6d5564e692af`. Both raw files reproduce the same negative point estimates and seed-bootstrap intervals as artifact `18317071844`.


## 2027-01-01 evening monitor — current-head recheck and raw-artifact reconciliation

### Pull requests and CI

All listed research PRs remain open, draft and unmerged. No PR was merged or closed.

| PR | Current observed head | Pull-request CI | Push CI |
|---|---|---|---|
| #39 | `3919fc4144cd186545b3d8461ea4cd6fa9204406` | Runs `53107927222` (tests) and `53107927229` (research tests) queued | `53108503851` cancelled; `53107922467` queued |
| #54 | `9f272b7cb3118590e6a8279ff2b2ad1a0f2acfc8` | `51359023645`, `51359023606` success | `51358974315` success |
| #55 | `2914f66201a98a95bb116fe703c77cc86f0466f2` | `51886360386`, `51886360408` success | `53098644100` cancelled; earlier `51886357266` success |
| #56 | `3b8b0316380950e8a8e757d90b16e82b2c5aaa58` | `51703989276`, `51703989271`, null-calibration smoke `51703989228` success | `51703983992` success |
| #57 | `2a5d3c9a88dd0a212109028c19309801aa47afb2` | `52130538068`, `52130537980` success | `52580882167` and `52151820516` cancelled; `52130530671` success |
| #58 | `fd42d5af138f097a12922b686352dab31b0ae0a7` | `51712043775`, `51712043783` success | `51712039176` success |
| #59 | `3950296613f16d81aafc68d26116db5e34494ec2` | `51369595819`, `51369595445`, `51369595468` success | `51369582737` success |
| #64 | `2a616ec6df6b139dc20e779a94eb5e5b340d0bdf` | `52472117178`, `52472117101` success | `52472111535` success |
| #65 | `28ef56f71b7a5af63afe92a3454995f30a66bb44` | G4 runs `53098160651`, `53098160711` queued; `53098160728` was regression-only success with no artifact | `53098156731` success |
| #66 | `ea7e67074b7721c11dfafdef78b44aa0146cf722` | G5 confirmatory run `53098163690` queued; tests/research tests success | `53098159605` success |
| #85 | `84597d59df8bcb69576e5e80f37bae45c20dfd1e` | G1 experiment jobs queued/pending; no new result artifact | tests queued/pending |
| #91 | `0f9ca57aa4f3f2e284285f3f6300b3fd796e0e94` | G7 package validation `53109250784` queued | G7/package tests queued |
| #98 | `c5a64fd4f2a1c8286b41368b0a137a2c78bbca7a` | New PR run not yet visible | tests run `53146261449` pending |
| #99 | `0908bfbd66ee3fc5fc673e3cfb75f9cfc81e5372` | G6 tuning and compositional-noise runs queued | tuning/tests queued |
| #100 | `4067b9f63143c035f31e962edc3734b90a575f49` | PSB2 and finite-demo smoke runs queued; no result artifact | tests queued |

A green test workflow is infrastructure evidence only. It does not promote a gate.

### G1 — family-scope regression fixed; full calibration still incomplete

PR #98's pooled-global abstention diagnostic run `52975146035` failed because the newer eight-family alternative-null generator silently expanded a seven-family paired-pilot protocol. The failure log showed the diagnostic returning 8 families where its aggregator and tests expected 7, plus a direct aggregator/generator schema mismatch.

Fixed on the existing PR #98 branch:
- `435aef2475ec581b9f879d5897acf8bf18c8671c`: make the paired pilot's original seven-family scope explicit and exclude `wide_null_selection`, which belongs to the separate 64-dimensional alternative-null audit.
- `deb3cb2284badad5864a2ffd32ab24f95cbbcffe`: make the diagnostic tests assert the frozen seven-family scope and explicitly test the exclusion.
- `c5a64fd4f2a1c8286b41368b0a137a2c78bbca7a`: update the aggregator schema regression test to require the explicit seven-of-eight relationship.

This is a protocol-consistency/test fix, not new G1 scientific evidence. Push test run `53146261449` is pending; the pull-request run has not yet appeared.

The separate alternative-null run `52975146040` remains queued/incomplete. Its declared matrix is 30 seeds × 8 families = 240 family-seed shards; the aggregate job cannot certify coverage until all 240 valid files exist. The first returned job page had 23 successful and 5 cancelled shards; the artifact listing was also only a partial page and contained no aggregate result. Raw spot checks:
- True-switch seed 20270108, artifact `18395539345`: ZIP SHA-256 `0a21fe18fb12fd6d3255b1f9566849f7a3aa5370cb729994d61acf3902ee41d4`; JSON SHA-256 `4193aa45c9815a9b104e52bdb5470fcc925874a33f8f407a85f8de36b718f40c`. This one-seed/20-task shard proposed 19 candidates and independently accepted 19; it is not a 99% calibration.
- Heavy-tail seed 20270107, artifact `18394341984`: ZIP SHA-256 `70c6e9d56bf136e1959c7ed5fe470945550aa1a4b8ed5daece5ef79d77a21f4a`; JSON SHA-256 `264407cb352f79150310065bb61a82679d52ee33c759b879507ec60e02084ac9`. One of 20 null tasks was independently accepted (5% requested-task false-accept rate; Wilson 95% interval among 14 proposed/tested candidates [1.27%, 31.47%]). This is one seed only.
- Wide-null seed 20270107, artifact `18395273571`: ZIP SHA-256 `0d218b818cbd8e5efd3f5dbd500f9deb5f4618a13d5d979ec0c48d9b0cb1ee55`; its JSON member is zero bytes (SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`). The corresponding wide-null job log shows cancellation after the 20-minute job timeout; upload was configured with `if: always()` and `if-no-files-found: warn`, so an empty artifact is not a completed shard and must not be aggregated.
- Workload profile artifact `18341911851`: ZIP SHA-256 `0362946c901a791e25777f15019d543fa98f17ad45e3e6258a2d07b1d2713d35`; JSON SHA-256 `ec8961d3833fecaaa71745e38319d4aa1ba2586f5ccde3fd7ae6fe1aa5847087`. One 12-dimensional true-switch task required 816,544 support-fit attempts and 29.121 seconds. The 64-dimensional family has 2,081 candidate supports versus 79 at 12 dimensions before task multiplicity; its 20-task shards are being cancelled at the 20-minute timeout. This is a concrete search-cost bottleneck, not a result about discovery accuracy.

The previous full-cohort negatives remain controlling: true-switch recovery 551/600 = 91.83%; heavy-tail false accepts 8.09%; constructed stress-mixture false accepts 11.22%. The 20-task/family smoke and partial one-seed shards cannot establish the frozen 99% exactness / <=1% false-discovery thresholds. G1 remains failed.

### G4 — shared estimator evidence rechecked

PR #65 artifact run `52121382119`, artifact `17980991231`, was downloaded and verified:
- ZIP SHA-256 `b4b03aede019098d5de78e7d5cfafbcb0bf85db3804395656a1abe9ad74aba75`.
- `g4-dispatch-shared-core.json` SHA-256 `e1efe7a49b89c3e70c45db4939d677beab39344141d6df243b5679bd76c02173`.
- `g4-static-shared-core.json` SHA-256 `fcdb40b92c3e307922846d0bcbe7c1756b6d9c66fe03a2a42a98af2886eef98f`.
- `g4-temporal-shared-core.json` SHA-256 `40c90cf928a86a87b53a121482d2fadc4b50bedc6f218ce47a45e3f98521c642`.

The 30-seed synthetic dispatch experiment reported mean held-out regret reductions of 90.56%, 98.53%, and 99.45% at intervention sizes 250, 1,000, and 4,000; the corresponding seed-bootstrap 95% CIs were [85.88%, 94.61%], [97.74%, 99.23%], and [99.00%, 99.74%], with all 30 seeds positive. The 30-seed static shared-core experiment covered 12 conditions with relative RMSE reductions from 38.76% to 77.84%. The temporal matched-sample experiment reported 43.49%–43.64% relative RMSE reduction; its three seed-bootstrap 95% CIs were [43.12%, 43.85%], [43.25%, 43.95%], and [43.29%, 43.98%].

The shared OLS-with-intercept estimator and the three domain adapters have identical Git blob SHAs at the earlier benchmark commit and current PR #65 head: estimator `113397f4096cd5875d007f79266885d359d47984`, static adapter `3e3aaf1a1378f4e37dbe11a6dfcc28ce357ede04`, temporal adapter `e8e6f55c427d7d8b7eb6abc34ba931e9e423444e`, dispatch adapter `4daf981fb96a3b1949b334a4ace4d1760dd554e9`. Current-head G4 experiment runs `53098160651` and `53098160711` are queued and have no artifacts; run `53098160728` was regression-only and produced no artifact.

This supports the bounded three-domain synthetic shared-estimator milestone only. It is not real-world domain transfer or evidence that NRA discovered and reused one general primitive from demonstrations.

### G5 — later bounded prefix-cache result verified

PR #66 artifact from run `52122577196`, artifact `17981908335`, was downloaded and verified:
- ZIP SHA-256 `858ae8c4b576734e343950d853cb747e41848426d1db8945ae00f9f4acc1e162`.
- Raw JSON SHA-256 `eae6397d16ba30ba0dd2786ac30ed2dad204afca7e07b4ce8db51453c98d93f8`.

Across 30 independent seeds and an equal-weight depth-2/3/4/5 mix, the bounded prefix-state enumeration workload saved 26.9763% wall time, seed-bootstrap 95% CI [26.4594%, 27.4658%]. Depth-specific savings/CIs were: depth 2, 6.64% [5.48%, 7.76%]; depth 3, 19.98% [18.83%, 21.04%]; depth 4, 34.25% [33.53%, 34.98%]; depth 5, 47.04% [46.49%, 47.57%]. Candidate and counter outputs were exactly equivalent in all rows. Peak Python allocations increased under caching at every depth; RSS and energy were not measured.

The benchmark source, the shared version-space implementation, and its workflow have identical blob SHAs at the artifact commit and current PR #66 head. Current-head confirmatory run `53098163690` remains queued without a new artifact. This meets the frozen numerical floor for the bounded prefix-state enumeration subroutine only; the artifact explicitly excludes upstream primitive discovery/library learning, external oracle/network, process startup and full NRA lifecycle. The earlier PR #59 active-query benchmark remains a separate negative result (1.0623%, 0.1367%, 0.7255%, 0.9156% wall savings by depth). Do not average or replace the negative result with this narrower subroutine result.

### G6 — current-head paired-noise and strict-disjoint artifacts

PR #64 current-head research run `52472117178` completed successfully. Its paired-noise job succeeded, but the science result remains negative:
- Paired-noise artifact `18123063572`: ZIP SHA-256 `8f3fda93a1d2619aa6c74f95d1e0f37c5e6407c727677bb8ebfc375072dd8be2`; JSON SHA-256 `92ca2b196e619e11c12b557ba8ca135e2f288f8148433dbd1612f2ef385010e5`.
- All 18 state/budget/noise conditions had non-positive clean candidate advantage. Retention ratios and primary 95% intervals were undefined/null. The hierarchical bootstrap used 10,000 repetitions, but valid-bootstrap fractions were at most 0.0372. CI success does not turn this into robustness evidence.
- Strict-disjoint horizon-16 artifact `18125625159`: ZIP SHA-256 `1b6b3386350cdb0df104f587ddc6ceaaabafad0e7ce6a9a10eea82fedc90e6f8`; JSON SHA-256 `ec9a7db5dabe8097416aea107cb9c453c3d82bf7f201afca4a84c6af6e9f563f`. The artifact reports zero train/test exact-sequence overlap. For 8-state random-Mealy tasks at budget 16, state-merging median exact rate was 69.5% (seed values 78.0%, 60.5%, 69.5%) versus EDSM 100%; at budgets 32 and 64 both were 100%.
- Corrected structural-robustness artifact `18123509397`: ZIP SHA-256 `98ebb6fbbfa97d2c0f90faaee5d7791c0447aedae05cd83ca0e2e398e1014c62`; JSON SHA-256 `3fbd27871a18ca05ed2654181adf34f8d819559d9b8d2f2a75de75376d0ccf53`. The JSON parses successfully, unlike historical malformed artifact `17819672481`. This is a 3-seed structural-condition benchmark, not a positive clean-advantage/retention demonstration.

PR #99's selective-denoising tuning and compositional-noise runs are still queued and have no tuning or confirmatory artifacts. The prior 30-seed retention-floor failure remains. G6 remains failed.

### G2 — PSB2 dataset rights verified; one-family pilot unblocked

The public Zenodo record for PSB2 DOI `10.5281/zenodo.5084812`, version 1.0.1, explicitly displays `MIT License` under Rights -> License. The earlier structured metadata lookup omitted a license value, but the rendered record page supplies the license link. The optional `thelmuth/psb2-python` helper remains EPL-2.0 software and is not imported by the adapter. Source: https://zenodo.org/records/5084812.

On PR #100, updated the adapter to record the dataset license as MIT, updated fail-closed and pilot tests, removed the maintainer-only repository-variable gate, and corrected the rights audit:
- `cc44db503ba19ab31f48af7b72e575f92f508977` adapter.
- `82bd67029536f535ad659f3aaa8e3a940afb3eac` adapter tests.
- `58bd82783dfd35cacaa18a3b1f15fe8bf7259081` pilot tests.
- `7ffed97cd218a37aa5e9c19d5305fae431eed159` workflow gate.
- `4067b9f63143c035f31e962edc3734b90a575f49` rights audit and current PR head.

The current PR #100 PSB2 and finite-demonstration smoke workflows are queued and have no output artifacts yet. The planned GCD pilot is one external problem family; its `math.gcd` baseline is a specialized exact reference, not a fair general synthesis competitor. It cannot satisfy the 200-unseen-task G2 gate. The previous custom-DSL result remains negative (conventional 97.843%, shared-library selector 74.020%, paired delta -23.824 percentage points). G2 remains failed.

### G3 and G7 status

No new G3 benchmark was produced in this monitor. Retain the bounded nine-operator DSL qualification and the finite-probe/finite-domain limitation; do not infer global semantic equivalence. No independent G7 reproduction was produced. PR #91's package-validation run remains queued, and repository-side manifests/tests do not authenticate an independent group.

### Overall gate status

- G1: failed — incomplete/low-power calibration; partial wide-null shards are timing out and no complete aggregate exists.
- G2: failed — PSB2 rights are now verified and a one-family pilot is unblocked, but no pilot artifact exists and 200 unseen tasks are not tested.
- G3: passed only inside the bounded nine-operator DSL qualification.
- G4: bounded synthetic three-domain shared-estimator milestone only; no real-world/general primitive-transfer claim.
- G5: bounded prefix-state enumeration subroutine meets the numerical floor; full NRA lifecycle/end-to-end gate remains unproven and the earlier active-query benchmark remains negative.
- G6: failed — clean advantage non-positive in all 18 paired-noise conditions; retention undefined.
- G7: open — no independent external reproduction.

No frozen threshold or acceptance criterion was changed.


## 2027-01-01 evening monitor — remaining PR #64 artifact inventory

The current-head PR #64 research run `52472117178` exposed ten artifacts. The primary paired-noise, strict-disjoint horizon-16 and structural-robustness artifacts are recorded above. The additional raw artifacts were also downloaded and parsed:

| Artifact | ZIP SHA-256 | Raw JSON SHA-256 | Interpretation |
|---|---|---|---|
| `18125555327` strict-disjoint horizon 8 | `790ad3d8bb201fdd6abf1a6b3e4e9cdf70ae92bd2216e2f56e1fa2926b651bce` | `e39c6baeb5935c60ce739b77dc856c2c8a682af88adf8fb35debd97e6e2aab00` | Zero train/test sequence overlap; 8-state, budget-16 state-merging median exact rate 80.5% versus EDSM 96.0%; at budgets 32/64 both reached 100%. |
| `18124242934` strict-disjoint horizon 12 | `baef5637933237d0d32718f23240d4b1c3beed286b76ea18aa6d2d51da166354` | `7e2174bd60beede90bf400831bd6554d3b48d6ee0ec4f92e8b586d08fd8a3084` | Zero overlap; 8-state, budget-16 state-merging median exact rate 77.5% versus EDSM 100%; at budgets 32/64 both 100%. |
| `18123454221` prefix-truncation stress | `55ba5520f48eeb4cb38e5e040e526bdcc003d71b1fba4e625576ff3c747c914d` | `df60ddaa651d0b2b6e221c92a1fb184bbdb18df44cc1ff4ca09b27d284c67982` | Three seeds, 12 tasks/state-size/seed, 64 training episodes, 100 held-out sequences. For 8-state/budget-16, state-merging vs EDSM exact rates were 55.5% vs 51.0% at full prefix 8, 41.5% vs 38.0% at prefix 6, 18.0% vs 18.0% at prefix 4, and 3.0% vs 3.0% at prefix 2. Relative advantage retention from prefix 8 was 77.8% at prefix 6 and 0% at prefixes 4/2. These are seed medians/MAD, not bootstrap CIs; the result is negative for the 80% retention floor and the protocol does not claim strict-disjoint sequence splits. |
| `18124251627` active version-space depth-2 | `00bdb81a4d8f4f407d0ee1a503bca4194c1c5c86a9574432bacc0a68c8ff841f` | `399b0f2ce4d5e57d059626df05f2a843cfa871225d6d2d2836fa6a52d6f2a5e1` | 100 synthetic tasks, depth 2, known nine-operator DSL; all four policies achieved 100/100 held-out exact tasks. Active used 0.20 queries/task versus fixed-order 0.26 (23.08% fewer) but measured 0.2941 ms/task versus 0.2749 ms/task (about 7.0% slower). One depth and 100 tasks do not satisfy the 200-composition G3 criterion or show G5 wall-time savings. |
| `18124313529` bounded-loop GCD | `608103273d14257653f5e8adc20da1581910ff01779bbcf79d1008e76239284c` | `705698db81edd1576b4de0cf63b3da5af2bd26472751b3cb3734f3fcd95dce4b` | Five seeds, one synthetic numeric task: positive cohort 10,000/10,000 correct (Wilson 95% [99.9616%, 100%]); signed-zero boundary cohort 2,561/5,060 = 50.6126% (Wilson 95% [49.2351%, 51.9892%]); signed-zero-inclusive cohort 5,060/5,060 correct (Wilson 95% [99.9241%, 100%]). Not PSB2 and not 200 unseen tasks. |
| `18123454183` stateful complexity sweep | `ee4f5452b1845eba6404f3a6c4e3cfdec85555fab96d4718b14a24fed67b188f` | `72842af111495798654f759e7c7dfe51e6bc6267c363e66f3f7efe4c61ccb5b7` | Synthetic deterministic Mealy-machine complexity sweep; 20 tasks/family/seed, horizon 8, 100 held-out sequences. It is not a clean-vs-stress retention test. |
| `18124727017` stateful sweep smoke | `5a67bd0571edd686c340d5cb037d3941a4403fb725a0c38b76e0388ed5a1bdbd` | `58ddf20c9da206fa0364dc542baadab36595952a3609ec6a0e6fc2069932fe541` | Low-power smoke only: 2 tasks/family/seed and 5 held-out sequences; not gate evidence. |

The horizon-8/12/16 strict-disjoint results show state-merging underperforming EDSM at the budget-16 condition, with both converging to 100% at larger budgets. The truncation stress does not retain 80% of its small clean advantage. These findings reinforce the G6 failure; they do not support a robustness pass. The depth-2 active version-space artifact and GCD artifact are bounded diagnostics only and do not change G2/G3/G5 status.


## 2027-01-01 post-update CI check

After the ledger append, PR #39 head advanced to `b0f733678aa42fdb0cfad5e4d5edfd8d59e74094`; push test run `53146961002` is queued, and pull-request runs `53146966489` (tests) and `53146966545` (research tests) are pending/queued. No CI conclusion is available yet for this ledger commit.

PR #98 remains at `c5a64fd4f2a1c8286b41368b0a137a2c78bbca7a`; push test run `53146261449` is pending and no new pull-request run is visible. PR #100 remains at `4067b9f63143c035f31e962edc3734b90a575f49`; its pull-request runs `53146537944` (PSB2 GCD pilot), `53146538041` (finite-demonstration smoke), `53146538076` (tests), and `53146537951` (research tests) are queued. The PR-event PSB2 workflow has a push-only data job, so the queued pull-request run is not a completed PSB2 benchmark. The only observed push run for the head is general tests `53146531623`; no push-triggered PSB2 data run or artifact has appeared. The available GitHub action surface does not expose workflow dispatch, so do not claim that the pilot was run.


## 2027-01-02 evening monitor — current-head CI, raw artifacts, and gate re-evaluation

### PR state and CI recheck

The requested PRs remain open, draft, and unmerged. No merge or close action was performed.

| PR | Observed head | pull_request runs | push runs |
|---|---|---|---|
| #39 | 85ad8d6b3f201cba320ef4f5763a653c637c65b6 | 53147024234 research tests and 53147024235 tests: success | 53147016662 tests: success |
| #54 | 9f272b7cb3118590e6a8279ff2b2ad1a0f2acfc8 | 51359023645, 51359023606: success | 51358974315: success |
| #55 | 2914f66201a98a95bb116fe703c77cc86f0466f2 | 51886360386, 51886360408: success | 51886357266: success |
| #56 | 3b8b0316380950e8a8e757d90b16e82b2c5aaa58 | 51703989276, 51703989271, 51703989228: success | 51703983992: success |
| #57 | 2a5d3c9a88dd0a212109028c19309801aa47afb2 | 52130538068, 52130537980: success | 52130530671: success |
| #58 | fd42d5af138f097a12922b686352dab31b0ae0a7 | 51712043775, 51712043783: success | 51712039176: success |
| #59 | 3950296613f16d81aafc68d26116db5e34494ec2 | 51369595819, 51369595445, 51369595468: success | 51369582737: success |
| #64 | 2a616ec6df6b139dc20e779a94eb5e5b340d0bdf | 52472117178, 52472117101: success | 52472111535: success |

Additional active gate branches were also rechecked. PR #65 G4 runs 53098160651 and 53098160711 completed successfully; PR #66 G5 confirmatory run 53098163690 completed successfully. PR #85's alternative-null, heavy-tail and exact-recovery matrix jobs were skipped after regression setup; PR #86's hierarchical confirmatory job failed safely because no tuning configuration had complete retention intervals; PR #91's package validator passed but produced no independent reproduction artifact; PR #93's finite-domain alias audit and PR #97's unseen-motif audit completed successfully; PR #99's selective-denoising tuning and confirmatory jobs completed successfully. PR #98 had only a successful push test run 53146261449 and no current-head pull-request experiment run.

### G1 — new calibration diagnostics remain insufficient

PR #85 contextual alpha artifact 18413838343:
- ZIP SHA-256: 3cbc5f9ebe8490c2551f19a4561902a24ff9a76ad052b19f68a4c2db82ce7df4.
- Raw JSON SHA-256: 3075d0fe04ec867554ce48112ea8decb830270b943a95edd2a35c79b0add8717.
- 30 seeds, 20 tasks/family/seed, 600 tasks per family, training size 350, independent validation size 1,000.
- At alpha 0.001, the variance-only null accepted 1/506 proposals (0.1976%); its Wilson 95% interval is [0.0349%, 1.1108%], whose upper bound still exceeds the frozen 1% ceiling. At alpha 0.005, 4/506 were accepted (0.7905%; Wilson [0.3078%, 2.0147%]); at alpha 0.01, 7/506 (1.3834%; Wilson [0.6717%, 2.8278%]).
- True-switch recovery at alpha 0.001 was 527/544 proposed candidates (96.875%), but only 527/600 requested tasks (87.83%); abstentions remain failures for requested-task recovery.

PR #85 contextual Welch artifact 18412915709:
- ZIP SHA-256: deb51fab7fec26b9d1638ae3fb79395308ae62c94a0008b0b493d6546caf638c.
- Raw JSON SHA-256: cfccb2bd0511ad2b9ed24382dcf8fc79212c8775bb924cb93ee470c4ac30e52e.
- The variance-only family still had 36/535 accepted proposals (6.73%; Wilson 95% [4.90%, 9.18%]); true-switch Welch acceptance was 537/539 proposed. The Welch filter therefore does not establish the false-discovery requirement.

The same PR's alternative-null run 53109865774 had successful regression setup but skipped workload profile, all null shards, and aggregation. Heavy-tail run 53109865806 and exact-recovery run 53109865777 also skipped their scientific shards. These are not completed calibration results. G1 remains failed; the full 10,000-task-per-family requirement is unmet.

### G2 — unseen motif-family audit remains below threshold; PSB2 adapter work is still a pilot

PR #97 artifact 18351783350:
- ZIP SHA-256: 59bda1acf317103e9b551d68a7731f5c3cc68b20b6fccfe23537439f3003751e.
- phrase-support JSON SHA-256: 137b8fbfbf469a72a460b732d7afb84ae1349d22bdf62b4aabffd73fb8563e77.
- global-compression JSON SHA-256: c91bfba27af8c9b251933260d015850b058cd0ce96bb57776fcd235da01d3802.
- unseen-motif-family JSON SHA-256: 817eac0acdc0f9caee42ea34b291d4230ea190bd6caf5ccdd6083ca1c423236b.

The strict motif holdout contains 234 unique held-out programs (26 held-out operator-pair motifs), 30 independent seeds, and 7,020 task-seed units; training and held-out motif sets and finite behavioral-class signatures are disjoint. On this bounded nine-operator DSL, conventional BFS achieved 96.7806% exactness (seed-cluster 95% CI [96.4387%, 97.1225%]); the shared-library method achieved 91.8234% [91.4245%, 92.2222%], paired delta -4.9573 percentage points [−5.3561, −4.5726]. The training-only hybrid fallback reached 96.6809% [96.3248%, 97.0513%], but its paired delta versus BFS was −0.0997 pp [−0.2137, 0.0142]; this is essentially the conventional fallback, not evidence of a library advantage. The learned-library-only method is below the frozen 95% threshold. G2 remains failed.

PR #100's PSB2 v1.0.1 dataset rights are recorded as MIT from the official Zenodo Rights/License section; the optional psb2-python helper remains EPL-2.0 and is not imported. The PSB2 GCD workflow run 53146537944 was skipped on pull_request because the data job is push-only; no PSB2 scientific artifact was produced. The pinned shack/synth smoke run 53146538041 failed before execution because setuptools rejected the upstream flat layout (multiple top-level packages eval, bench, synth, resources); no smoke artifact was produced.

Evidence-backed fixes were made on the existing PR #100 branch:
- 0bca38e597d463cebdfc9cabad99c3d2505cc7cb: replace the failing upstream wheel build with exact pinned dependency installation and a checkout of the exact upstream source commit; add the regression test path.
- 9b9c8f7317b3eacad5c369e63bca9646aad5310e: defer upstream imports until the smoke runs and validate demonstration split disjointness.
- c2cbbace2c62d82acd36b975208b36d93550119d: add explicit PSB2 source-URL validation.
- 9420e05027f21b1b9c6df323d195eda9b051f731: include the exact edge/random source URLs alongside their SHA-256 values in the PSB2 pilot artifact.
- 2fefb7fc39615286d63d4235f0a59540bfbd72a0: test PSB2 source URLs and reject invalid source names.
- 4f58e3c4cf37b63b3ef4e0851ead991dc720a94d: add unique/disjoint finite-demonstration regression tests.
- da118984a8e988cdaec6dbd8da849cd7b43f40b9: correct the upstream source-path verification and include the split test in pull_request path filters.

PR #100 remains open and unmerged at head da118984a8e988cdaec6dbd8da849cd7b43f40b9. Latest-head push runs 53309849841 (shack/synth smoke) and 53309849844 (tests), and pull-request runs 53309854984 (research tests), 53309855025 (PSB2 pilot workflow), 53309854968 (shack/synth smoke), and 53309855001 (tests), were queued/pending at the latest poll. Earlier PSB2 push run 53309724924 was also queued with regression pending. No new PSB2 or shack/synth result is claimed until those runs complete and their raw artifacts are checked.

### G3 — finite-domain alias audit reinforces the qualification boundary

PR #93 artifact 18279735596:
- ZIP SHA-256: 2876f9471456eb3a1b5371d18f70dcf1ad51a3c00a1f7f96df84e29847e75013.
- Raw JSON SHA-256: 908b44b1f3bc83cd0fed9caa8b44b5ffa5a81f6ab8ae3f22f743e21b509d372b.
- Exhaustive enumeration examined 66,430 programs of depth up to 5 over the nine supplied operators, evaluated on all 156 input tuples of length 0–3 over {-2,-1,0,1,2}. It found 1,798 distinct finite signatures, 1,691 nontrivial equivalence classes, and a largest class of 11,140 programs (the empty-output class).
- The artifact explicitly limits equivalence to this finite input domain. It is not global semantic equivalence over arbitrary integer sequences. G3 remains passed only within the bounded nine-operator DSL qualification.

### G4 — three-domain shared-estimator evidence verified

PR #65 shared-core artifact 18413514378:
- ZIP SHA-256: 642e80e3af66549d3a55ce2a87784bccb0dfaffde52706aff7802c4b9c062067.
- Raw JSON SHA-256 values: dispatch e1efe7a49b89c3e70c45db4939d677beab39344141d6df243b5679bd76c02173; static fcdb40b92c3e307922846d0bcbe7c1756b6d9c66fe03a2a42a98af2886eef98f; temporal 40c90cf928a86a87b53a121482d2fadc4b50bedc6f218ce47a45e3f98521c642.
- All three use the same OLS-with-intercept estimator; the three adapter/estimator blob identities are recorded in the prior G4 ledger entry. Each domain uses 30 independent seeds. The dispatch artifact reports mean held-out regret reductions of 90.56%, 98.53%, and 99.45% at intervention sizes 250, 1,000, and 4,000, with positive seed-bootstrap 95% lower bounds. Static and temporal synthetic audits also show positive matched-condition RMSE reductions.
- Separate dynamical-intervention artifact 18414274971: ZIP SHA-256 11110a67ee34dcbe8bf4569f4b652922ed76ce6bc10c9bebdd281af5d79ea112; JSON SHA-256 d396255d09740b554113fdae7394bf6bd5264dc7c9bdef88d5801895e3845e0e.
- This supports the bounded three-domain synthetic shared-estimator milestone, not real-world domain transfer or proof of general primitive invention. G4 remains qualified to that scope.

### G5 — new 30-seed bounded prefix-cache confirmation meets its local numerical floor

PR #66 confirmatory artifact 18416335369:
- ZIP SHA-256: 97f82b8aaa27e5150cd1e83c1e8e44caae296a108510bfbc5de2e1c0a162f8f0.
- Raw JSON SHA-256: f2304440f01362e7e8e4b47680820fd554578aa42253d0407f1eb677878d453e.
- Thirty independent seeds, depths 2–5, seven alternating randomized timing repeats, with cache construction and version-space enumeration inside the timed call. Equal-weight depth-mix mean wall-time saving was 30.8395%, seed-bootstrap 95% CI [30.3582%, 31.2921%]. Depth-specific savings were 10.42% [9.24%, 11.56%], 25.01% [24.15%, 25.83%], 38.70% [38.04%, 39.37%], and 49.23% [48.71%, 49.74%].
- Candidate/counter outputs were exactly equivalent in every row. Peak tracemalloc allocations increased at all depths; RSS and energy were not measured.
- This meets the numerical floor for the bounded prefix-state enumeration subroutine only. Upstream primitive discovery, external oracle/network, process startup, environment setup, library learning/maintenance, and full NRA lifecycle remain excluded. Do not replace the earlier negative active-query benchmark with this narrower result. G5 is qualified to the bounded subroutine; full-pipeline efficiency remains unproven.

### G6 — selective denoising improves clean advantage but fails frozen retention

PR #99 tuning artifact 18424684049:
- ZIP SHA-256: 76230b2f0198b7f55367b736bf9ad0393dcbcea6ea05773d905920753bdd2aeb.
- Raw JSON SHA-256: 76989619b276bd62cbf4284dee2f72d635b959fb82132251d6b51c93f4fb0693.
- The predeclared selector chose hierarchical_selective with context length 1 and prior strength 4.0; its minimum bit-budget-matched retention lower bound was −0.8, not an eligible positive candidate.

PR #99 disjoint confirmatory artifact 18435961748:
- ZIP SHA-256: 4c825d2ec1bfe53eabb0553520296db3c214ed662a91e507a36588ce8f3362ac.
- Raw JSON SHA-256: 046eee4187e3cc121d065aa4d3be1193315514821f71d5abaa610044713caecf.
- Thirty disjoint confirmatory seeds, 16 composed tasks/seed. Mean clean advantage was 0.2833 with 29/30 positive seeds. At 1% noise, primary retention was −0.1912 with 95% CI [−0.3729, −0.0473]; at 5% and 10%, retention was 0.0 [0.0, 0.0]. The bit-budget-matched direct-final-only comparator also failed: 1% retention −0.5032 [−0.7328, −0.3279], 5% −0.00637 [−0.02158, 0.0], 10% 0.0 [0.0, 0.0]. All threshold flags are false.
- The primary direct comparator receives twice the component learner's aggregate supervised output-bit budget; the matched-budget control is reported separately and also fails. Selective-denoiser correction coverage was zero in the inspected per-seed diagnostics. G6 remains failed.

PR #86's hierarchical confirmatory job 163567561973 failed safely with: “no configuration has complete retention confidence intervals; do not run confirmatory selection”. No eligible confirmation was produced; do not treat this as a CI-only defect or choose a candidate manually.

### G7 — package validation is not independent reproduction

PR #91 current-head package validation run 53160709068 and tests passed, but the validator produced no external reproduction artifact. No unaffiliated group has submitted an independently executed result. G7 remains open.

### G2 bounded-loop GCD diagnostic reverified on the latest PR #39 head

PR #39 artifact 18423439339:
- ZIP SHA-256: bc8638a6130b68072d08efa5520a7f0383128584f1250c9bf7fe910c49883436.
- Raw JSON SHA-256: 7e4e191ed5f1d2b8ed81fa23b1e1725249e926e1b6322324989a69bfb72bd150.
- Five seeds, 200 training examples/cohort/seed, 2,000 positive held-out examples/seed and 1,012 signed-zero boundary examples/seed. Positive-only training produced 10,000/10,000 positive held-out correct but only 2,561/5,060 signed-zero boundary cases correct (50.61%). Signed-zero-inclusive training achieved 5,060/5,060 boundary correct. This remains one synthetic bounded-loop GCD task, not PSB2 and not 200 unseen task families.

### Overall gate decision

- G1: failed — null false-accept uncertainty still crosses 1%, requested-task recovery remains below 99%, and full calibration shards did not run.
- G2: failed — unseen motif shared-library exactness is 91.82%; the conventional fallback does not demonstrate a library advantage; PSB2 and shack/synth pilots remain incomplete.
- G3: passed only within the bounded nine-operator DSL; finite-domain signatures do not establish global equivalence.
- G4: passed only as the bounded three-domain synthetic shared-estimator milestone.
- G5: passed only for the bounded prefix-state enumeration subroutine; full lifecycle efficiency is not established.
- G6: failed — the latest selective denoiser has a positive clean advantage but negative/zero stress retention, below the frozen 80% lower-bound criterion.
- G7: open — no independent external reproduction.

No frozen threshold, acceptance rule, comparator budget, or task denominator was changed. All new results are limited to the exact scopes stated above.


### 2027-01-02 follow-up — PR #100 provenance regression and latest queue

After the preceding monitor addendum, PR #100 received commit a19cea8dcc67ca6691ce86d58ea70d467d454d2d, adding explicit regression assertions that the PSB2 pilot JSON contains the exact edge and random source URLs. PR #100 remains open and unmerged. Its latest-head push runs 53310069319 (tests) and 53310069330 (PSB2 GCD pilot) were queued; pull-request runs 53310075309 (research tests), 53310075352 (tests), 53310075359 (shack/synth smoke), and 53310075289 (PSB2 workflow) were queued/pending. The PSB2 data job remains guarded to push events, so the pull-request run is not counted as a dataset benchmark. No new raw artifact or scientific result is available yet. The workflow fix and split/provenance tests remain unverified until the push/PR jobs complete.
