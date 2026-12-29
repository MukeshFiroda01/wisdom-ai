# NRA Seven-Gate Evidence Ledger

**Branch:** `research/nra-library-generalization-controls`  
**Ledger revision:** created after commit `691b0648cd178f39f1adf07d38053a7a371856dd`  
**Overall acceptance:** **1/7 fully passed** (G3, bounded known-DSL scope; latest audit addendum below)  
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
**Status: NOT PASSED; NO QUALIFYING THREE-DOMAIN DEMONSTRATION.**

Current evidence spans multiple *synthetic problem families*, but that is not equivalent to transfer across three independent domains. The repository audit identifies fragmented workstreams rather than one end-to-end learner tested across independent domains.

Source: `OVERALL_ARCHITECTURE_AUDIT_AND_RESEARCH_DIRECTIONS.md`.

Missing for pass:
1. Select at least three structurally independent domains and public or independently sourced task suites.
2. Freeze one representation/learning protocol before transfer evaluation.
3. Measure zero-shot and adaptation performance, sample/compute budgets, and domain-specific baselines.
4. Demonstrate transfer without hand-authoring domain-specific rules after seeing the test tasks.

### G5 — Efficiency
**Status: NOT PASSED.**

Evidence:
- Active version-space selection at depths 4–5 improves wall time by only about 0.51% and 0.64% relative to fixed order in that benchmark.
- Predictive-state incremental update reduces transition evaluations from 125,250 to 500 for a 500-step sequence, but this is an operation-count result. It does not establish lower wall time, RSS, energy, or total cost; stale transition models still drift.
- Compact finite transformation representations show large speed advantages in a narrow known family, not a general end-to-end architecture advantage.
- Existing studies do not jointly account for discovery/training, conversion/compilation, warmup, inference, updates, storage, maintenance, and reuse break-even.

Sources: `BEHAVIOR_NORMALIZED_VERSION_SPACE_MULTI_SEED_RESULTS.md`, `PREDICTIVE_STATE_UPDATES.md`, `DECEMBER_18_RESEARCH_EVIDENCE_AUDIT.md`, `ACTIVATION_BACKEND_RESULTS.md`.

Missing for pass:
1. Run matched end-to-end baselines at equal quality and coverage.
2. Measure wall-clock median/p95, CPU, process RSS, allocations, persistent storage, update/retraining, and energy where available.
3. Include setup/discovery/compile costs and amortized cost at reuse counts 1, 10, 100, and 1,000.
4. Use independent seeds and paired uncertainty intervals; require ≥10% saving with 95% CI lower bound >5%.
5. Avoid using operation counts or tracemalloc alone as substitutes for hardware cost.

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


## 2026-12-25 G6 artifact integrity follow-up (PR #64)

- Workflow run: https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/51711226414
- Artifact `stateful-strict-disjoint-h16` (ID `17820390660`): ZIP SHA-256 `2066eaee25e77ef98d598bbb7de35488f44f444bc98af27beb9c5c2f18e348aa`; contained JSON SHA-256 `7ce1ba803a24fd404ed9840c3ecde26e2ad9bb3398d6ae5c1b850e10a9ea8aa9`. Strict JSON parsing succeeds. Configuration: 20 tasks/configuration/seed, 3 seeds, 4/8 nominal state tiers, budgets 4/8/16/32/64, 100 held-out sequences/task, strict unique-disjoint split. Maximum reported train/test overlap is zero.
- At nominal 8 states and budget 16, NRA state-merging median exact rate is 0.695 (seed medians 0.78, 0.605, 0.695), versus EDSM 1.0 in all three seeds. At budget 32 and 64 both reach 1.0. At 4 states, both state-merging and EDSM reach 1.0 for budgets 16/32/64. These clean results do not establish a positive clean advantage for the candidate and cannot satisfy G6.
- Artifact `stateful-structural-robustness` (ID `17819672481`): ZIP SHA-256 `d03105ecbcd9c550297c3297e6bede4658c99e00121ef49d8258c84ac8dbac94`; contained JSON SHA-256 `f602a082b603605604515214447071b33c310276f43d1627f26ed0f448dbc5fc`. JSON parsing fails with trailing literal bytes `\\n` (2 bytes) after the closing object. This artifact is retained as malformed historical evidence and is not used for scientific conclusions.
- Root cause: PR #64 branch's structural benchmark writer used a doubly escaped newline. Corrected on this branch in commit `6d07b69c3b189f58621f6466364ffc046ce416b1`; added a CLI strict-JSON regression test in commit `c4bf88ddcf8654c9e84037c8c1394c7586d0b279`. The fix is instrumentation/output integrity only. A fresh artifact and CI verification are required; no G6 status change.
- Artifact `bounded-loop-gcd` (ID `17820595736`): ZIP SHA-256 `60d57d71e089c9895dcd4de154f7914552c38a7f1b40f5bee8d23bc308d660a0`; JSON SHA-256 `785aa9c0e2e3b0e99c006ed3abe1a14f8b50f9d3b4c3321a6ea266f97ec4fb2e`. Positive-only cohort: 10,000/10,000 positive held-out correct but only 2,561/5,060 signed-zero boundary cases correct (50.6126%; Wilson 95% [49.2351%, 51.9892%]). Signed-zero-inclusive cohort: 10,000/10,000 positive and 5,060/5,060 boundary cases correct (100%; Wilson 95% [99.9241%, 100%]). This is one synthetic bounded-loop GCD task, not 200 unseen tasks or PSB2 evidence.
- Scientific decision: G6 remains failed; G2 remains failed. No threshold or acceptance criterion changed.


## 2026-12-25 follow-up: structural JSON regression-test correction

- On the PR #64 branch, inspection found the new CLI regression assertion checked for a literal backslash-plus-n suffix rather than a newline character. The writer correctly emits a newline, so the assertion itself was incorrect and did not validate the intended property.
- Corrected the assertion to check the actual newline character in commit 2348cc1c22ba183cf9ef5d78f14d5c1eef103e1d. This is a test-quality correction only. The associated push and pull_request CI runs 51775736464, 51775742019, and 51775742204 were queued/in progress at the time of this entry; no passing result is claimed.
- The previously malformed artifact 17819672481 remains immutable historical evidence. The corrected writer and test require a fresh structural-robustness artifact with strict JSON parsing before the integrity defect can be considered closed.
- G6 paired-noise artifact 17819243372 was independently downloaded and inspected: ZIP SHA-256 a14f8f7aacc9caae80f53249df4bc7c321cda59bfa5712bf3fd45a04a499d5c6; JSON SHA-256 92ca2b196e619e11c12b557ba8ca135e2f288f8148433dbd1612f2ef385010e5. It contains 10 seeds, 20 tasks/seed, 2 state tiers, 3 budgets and 3 noise levels (1,200 paired task-budget conditions). Clean candidate-minus-EDSM advantage is negative in all six state/budget cells (-0.02325, -0.00435, -0.00070, -0.09270, -0.01950, -0.00500). Across all 18 noise cells, valid bootstrap fractions range from 0% to 3.72%, far below the predeclared 95% validity requirement. All primary retention intervals are null and all threshold_pass values are false. Candidate fit validity collapses under noise (0/200 at 10% across all cells). This supports a negative G6 decision, not a pass.
- The 4/8-state strict-disjoint horizon-8/12/16 artifacts show zero reported train/test sequence overlap by construction, but remain synthetic and do not supply the predeclared clean-advantage-retention acceptance test.
- Scientific decision unchanged: G6 failed; G1, G2 and G5 failed; G3 remains a bounded nine-operator DSL pass; G4 and G7 remain open. No thresholds changed.


## 2026-12-27 G6 re-verification — latest PR #64 head

- Current PR #64 head: `b210045cbcb15c584ac4826f6aea85ccf2d34cc3`. Its pull-request workflows completed successfully: run `51885939045` (NRA research primitive tests) and `51885939067` (tests). PR remains open and unmerged.
- Fresh paired-noise artifact: run `51885939045`, artifact `stateful-paired-noise-robustness` ID `17888175014`; ZIP SHA-256 `5a3cdba2ad040b94dd741c74b9b579dda08fbc28a6bc3f3cb4c7ac19f4215497`; JSON SHA-256 `92ca2b196e619e11c12b557ba8ca135e2f288f8148433dbd1612f2ef385010e5`. It contains 10 seeds, 20 tasks/seed, state tiers 4/8, budgets 16/32/64 and training-output flip rates 1%, 5%, 10%. The 18 clean candidate-minus-EDSM comparison cells all have non-positive clean advantage (six distinct clean means: -0.02325, -0.00435, -0.00070, -0.09270, -0.01950, -0.00500). Consequently the retention ratio and primary 95% intervals are undefined/null in all 18 stress cells; valid bootstrap fractions range from 0% to 3.72%, not the required 95%. All `threshold_pass` fields are false. This is a valid negative result for the current learner/comparator pairing; it does not establish that every possible NRA mechanism must fail.
- Fresh strict-disjoint horizon-12 artifact: ID `17887229579`; ZIP SHA-256 `af0434915d68eb052408764790d58074964e8d2e2f07ad0037317d43a00437a1`; JSON SHA-256 `29b55ba2f76c62f59ddd21c0545e6aeec763392e1ffd872b7db6c2a3a00c0a42`. Three seeds, 20 tasks/family/seed, state tiers 4/8, budgets 4/8/16/32/64, 100 held-out sequences/task, binary sequence-space capacity 4,096; maximum mean train/test overlap is zero. At 8 states/budget 16, state-merging median exact rate is 0.775 (seed medians 0.615, 0.775, 0.865), versus EDSM 1.00 (0.885, 1.00, 1.00); both are 1.00 at budgets 32 and 64.
- Fresh strict-disjoint horizon-16 artifact: ID `17887967420`; ZIP SHA-256 `fa7124f5e72e10416016bf710699ba2649967a5085ab27f718673180c585fa92`; JSON SHA-256 `747df7181c74104354864cf356652c0dc9410e0ae58fd1b2f51af94a138b46b4`. Three seeds, same task/state/budget structure, 100 held-out sequences/task, binary sequence-space capacity 65,536; maximum mean train/test overlap is zero. At 8 states/budget 16, state-merging median exact rate is 0.695 (seed medians 0.780, 0.605, 0.695), versus EDSM 1.00 in all seeds; both are 1.00 at budgets 32 and 64.
- These strict-disjoint sweeps establish input-sequence separation for the synthetic binary Mealy-machine protocol. They do not measure clean-versus-stress advantage retention and do not replace the paired-noise retention test.
- **Decision:** G6 remains not passed. The paired-noise benchmark cannot define a positive clean advantage to retain; the disjoint sweeps show useful diagnostics but do not satisfy the frozen ≥80% retention criterion. No thresholds changed.


## 2026-12-29 G6 structural artifact re-verification — PR #64

- PR #64 head audited: `b210045cbcb15c584ac4826f6aea85ccf2d34cc3`. Push run `51885935157`, PR research run `51885939045`, and PR tests run `51885939067` completed successfully. This is execution evidence only.
- Fresh artifact from run `51885939045`: `stateful-structural-robustness`, ID `17888316332`. ZIP SHA-256 `5287eb51fd82dc689c204793e08756ee3e36907f5e07a9edf3ee624d8415f214`; JSON SHA-256 `0219b1e90ca80e3f03d1033f1c8fc13f5a3523b17f1de68442c4ccf2e4741ad0`. Strict JSON parsing succeeds. Configuration: 3 seeds, 8 tasks/configuration/seed, 12 alphabet/state configurations, budgets 4/16/32, 100 held-out sequences/task. All 2,592 learner rows are valid; maximum reported train/test input-sequence overlap is zero. Scope is synthetic deterministic Mealy machines.
- Across alphabet configurations, mean of per-configuration seed-median exact rates at 8 nominal states: budget 16 state-merging 0.3983 vs EDSM 0.5542; budget 32 state-merging 0.6117 vs EDSM 0.8200. At 4 nominal states: budget 16 0.7533 vs 0.8725; budget 32 0.9317 vs 0.9975. The candidate does not beat the comparator on clean exact accuracy in these aggregates. These descriptive averages are not independent-domain results or a G6 retention estimate.
- Paired-noise artifact from the same run remains negative: ID `17888175014`, ZIP SHA-256 `5a3cdba2ad040b94dd741c74b9b579dda08fbc28a6bc3f3cb4c7ac19f4215497`, JSON SHA-256 `92ca2b196e619e11c12b557ba8ca135e2f288f8148433dbd1612f2ef385010e5`. All 18 stress cells have non-positive clean advantage; retention and primary intervals are undefined, and all threshold flags are false.
- **Decision unchanged:** G6 is not passed. Strict-disjoint split integrity and successful CI do not compensate for absent positive clean advantage or undefined retention. No threshold or comparator was changed.


## 2026-12-29 follow-up: refreshed G1/G2/G6 artifacts and CI failure diagnosis

### G1 calibration artifact re-check
- PR #56 calibration run `51703989228`, artifact `17817226260` (`nra-g1-null-calibration`). ZIP SHA-256: `aac9ec5defcfe959dbee7bac0f55c4e051f9ae8a40f3d27460e226c88765046a`; inner JSON SHA-256: `a92ebc01d238640a3cf8b37790e043eb910bfd164e761e37d9f234e48ba1e90b`.
- Strict JSON parse succeeds, but metadata explicitly says `tasks_per_family=20`, `train_size=200`, `independent_validation_size=1000`. This is still smoke evidence, not the required 10,000 tasks per family or seven-family confirmation. The 0/20 false-accept count in some null families has a Wilson upper bound of 16.11%; it cannot support the <=1% requirement.

### G2 library-capacity sweep
- PR #74 research run `52151740522`, artifact `17998860687`. ZIP SHA-256: `c3f2b739f40527094ceafd7e3e98b72d14acdba8222187345b3148f82d2cd0e4`; JSON SHA-256: `a042232fb2d0f42993a5aacdbd14a25eb6c3bc1583b9e6efa9342c506edd75d1`.
- 30 seeds, 102 training programs/seed, 204 held-out programs/seed, supplied nine-operator DSL only. Direct depth-3 baseline mean exact rate 98.3007% (seed-cluster 95% CI [98.0229%, 98.5784%]). Library capacity 4/8/12/16 achieved 58.0719%/75.1634%/80.8824%/86.9935%, respectively. At capacity 16, paired delta vs direct depth-3 was -11.3072 percentage points (seed-cluster 95% CI [-11.7484, -10.8496]); selector chose mean 14.93 macros. The artifact reports negative lifecycle savings; its very large percentage magnitudes require denominator-aware interpretation and must not be mistaken for a positive efficiency result. This is a diagnostic on bounded known DSL tasks, not 200 genuinely unseen tasks.

### G6 paired-noise refreshed artifact
- PR #64 research run `52469773966`, artifact `18122273425`, 1,130,084-byte JSON. ZIP SHA-256: `f4fb7ce926c3ae79fb81c4887814f16b25f8f1ce87b602d4391ca3c6a48c6179`; JSON SHA-256: `92ca2b196e619e11c12b557ba8ca135e2f288f8148433dbd1612f2ef385010e5`.
- Strict JSON parsing succeeds. Protocol: 10 seeds, 20 tasks/seed, nominal states 4/8, budgets 16/32/64, 1/5/10% training-output flips, clean held-out labels, unique disjoint input sequences, hierarchical seed-then-task bootstrap (10,000 repetitions). All 18 condition summaries have non-positive clean advantage; retention remains undefined and threshold_pass=false. This remains a G6 failure. PR #64 research job completed successfully, but its separate PR pytest job was still in progress at audit time.

### CI failure root cause and corrective workflow commits
- Several new research-specific jobs failed before running their test modules because they installed NumPy/SciPy but omitted pytest. Raw job logs explicitly end with `No module named pytest`; these are CI dependency-setup failures, not failed scientific assertions.
- Corrected the existing research workflows by adding pytest to the relevant install commands, without changing benchmark code or acceptance criteria:
  - PR #78 branch: `8b26be6b2bf296103cc77eaac3b9c701984ae017`.
  - PR #82 branch: `e174e52834df958e7fc83dc915820fbd7cea3aab`.
  - PR #84 branch: `23b936da6d9550d223456c6b1de2323a23841239`.
  - PR #85 branch: `bb524236827c0a193d80dac2b112dba3b0000cb5`.
- New CI reruns are required to verify these dependency fixes. PR #76 also has a dedicated test job that failed with the same missing-pytest pattern; its workflow file needs separate inspection because it did not expose the same install command in the inspected workflow file.
- Other observed dedicated-job failures: PR #78 pair-lookahead, PR #82 pair-lookahead, PR #84 suffix denoising, and PR #85 high-dimensional null sweep. Each failed at test invocation due to missing pytest. PR #76 episode-budget test job failed for the same reason. PR #75's global-abstention and research-test jobs were cancelled; its mechanism-recovery and alternative-null shards were skipped, so those results are incomplete.

No gate status is promoted by these workflow fixes or artifacts. Frozen thresholds remain unchanged.


## 2026-12-29 continued audit — refreshed G2/G6 artifacts and CI

### G6: suffix-context and compositional-noise results

- PR #84 head `23b936da6d9550d223456c6b1de2323a23841239`; workflow run `52470286692` completed successfully. Its regression and confirmatory jobs both passed.
- Suffix-context sweep artifact `18122767667`: ZIP SHA-256 `9cfdb179f60361b2a80178e8dff0ebe11734f240c2b69d476ad2116916e805cb`; JSON SHA-256 `02c62911314373b9a7a09a1d932353bd05c7a080f578290c026cedfb73fd2c71`.
- Ten-seed suffix sweep tested context lengths 0, 1, 2, 4 and noise rates 0%, 1%, 5%, 10%. For every context length, clean compositional-reuse advantage over direct EDSM was negative: -43.75, -35.625, -35.625, and -34.375 percentage points respectively. Positive stress-only differences do not establish robustness because the required clean advantage is absent. Retention remains undefined; no G6 pass.
- Refreshed 30-seed compositional-noise artifact `18124115473`: ZIP SHA-256 `b7cf013283033c20985e062d2550657c6bf2eaf45a06366d9fc4f5064231c1bd`; JSON SHA-256 `7081ee74cdca3f18ef1ab086116149b2c5782363d91f709cbc71107203ee413c`.
- This run reports positive clean advantage (mean 0.3667; 30/30 positive seeds) against the two-output-bit direct comparator. However, the direct comparator receives twice the aggregate supervised output-bit budget. The explicitly bit-budget-matched final-output-only comparator has mean clean advantage 0.4271, but retention lower 95% bounds are -0.3696, 0.0000, and 0.0000 at 1%, 5%, and 10% noise. Retention means are -0.1707, 0.0098, and 0.0000. All conditions fail the required lower bound >=0.80; the artifact's overall gate acceptance is false.
- The 10-seed suffix sweep and 30-seed refreshed run produce different clean advantages despite overlapping seed IDs and related protocols. Treat them as distinct experiment configurations, not pooled evidence; investigate code/config/data-generation differences before drawing a consolidated conclusion.
- The newer 30-seed run is synthetic binary Mealy-machine composition only and is not independent real-world domain transfer or external reproduction.

### G2: refreshed selector diagnostics

- PR #78 pair-lookahead artifact `18123760885`: ZIP SHA-256 `dc714c325f6d1eb095acfc91af77cc8eebdb652aa38fb30e9b3b8a5a4ffad451`; JSON SHA-256 `e80cde1e3eaaa4f112ca1d0d4d69a542986dc97ccdcb102a1c3af860d68bc1db`.
- Ten seeds, 12 training tasks and six held-out compositions per seed. Direct depth-3 exact rate 90.0% (seed-cluster 95% CI 83.33–96.67%); greedy utility 91.67% (85.0–98.33%); pair lookahead 75.0% (68.33–81.67%). Pair lookahead did not outperform the direct baseline or greedy utility. This is a small bounded diagnostic, not the 200 genuinely unseen-task G2 criterion.
- PR #82 independently emitted the same pair-lookahead JSON content (JSON SHA-256 `cf7f4ddd2077b982d261a1851d9d568ef6a239a2886d6132473df66c4adfa632`, ZIP SHA-256 `caed845ea0a90bb6a816ced16640302255209bd332ba5d70493546583c395722`); its timing instrumentation differs, so retain it as a separate artifact rather than silently deduplicating.

### G2: task-coverage and support-ranked selectors

- Task-coverage artifact `18123413977`: ZIP SHA-256 `2be41e7f01b36858ff8d0a78fa176f77cb38e3bfe6828afa561137cc8c7dae54`; JSON SHA-256 `c7e716a1c24469c19142c9baaf541e0fc6a37863b15a464ad54ed3da7280b46c`. Direct baseline 98.30% (seed-cluster 95% CI 98.02–98.58%); task-coverage selector 71.31% (70.77–71.76%); utility-greedy 75.16% (74.82–75.51%). Task-coverage paired delta vs direct baseline -26.99 pp (95% CI -27.60 to -26.49 pp).
- Support-ranked artifact `18122894542`: ZIP SHA-256 `efce7223ad9ce976f9fac3bba55b793e418b7bc9bedbd3b921772210daff20e8`; JSON SHA-256 `1c07d704df00884e1dfdcd08e801dc54f9599c23e33042faa6de24359aabf2c2`. Direct baseline 98.30%; support-ranked 51.91%; utility-greedy 75.16%. Support-ranked paired delta vs direct baseline -46.39 pp (95% CI -46.70 to -46.06 pp). Mean end-to-end wall-saving fraction is -4.10 (negative savings, i.e. overhead), and utility-greedy -338.68; these are diagnostic single-pass timings, not repeated cost-gate estimates.
- These diagnostics use 30 seeds but only the supplied bounded nine-operator DSL and 102 training / 204 held-out programs per seed. They do not satisfy the 200 genuinely unseen-task generalisation criterion.

### CI status and gate interpretation

- PR #76 base-branch dependency correction commit `2d9a8cdb37186fd106cc10934df1b89f9f8115d7` has a successful push test run `52470978444`. PR #76's head has not yet been verified against the updated base branch.
- PR #64 new-head primitive tests and paired-noise experiment were still running at this audit snapshot; the separate test workflow run `52470329589` passed. The paired-noise scientific result above is from PR #84's completed confirmatory workflow, not PR #64.
- No gate status is promoted by CI success. G2 and G6 remain failed under the frozen thresholds; no thresholds or acceptance rules were changed.


### G2: active version-space bounded diagnostic

- Artifact `18124305044` from PR #78 workflow run `52470271023`: ZIP SHA-256 `2a31eb2a99eb6bf486a58aa07914e504fddcd1c760f73f966440745254de52c6`; JSON SHA-256 `746c72830f6973dc1f6b8fba064aa5bb1807aa68eb0d5aaee542b5513cd19e93`.
- One seed, 100 synthetic tasks, two training examples/task, 40-query finite pool, 16 independent signature probes, 100 held-out examples/task, known nine-operator DSL, maximum depth 2. Active, fixed-order, behavior-uniform, and MDL-behavior policies each resolve all 100 tasks on the finite query pool and achieve 100/100 held-out exact tasks.
- Active policy averages 0.20 oracle queries versus 0.26 for fixed order (23.08% fewer), but active end-to-end wall time is 30.47 ms versus 28.26 ms for fixed order (about 7.84% slower); query reduction is not a computational-cost saving here.
- Single seed and depth-2 bounded DSL are not the frozen G2 requirement of at least 95% on 200 genuinely unseen tasks. Finite signature probes establish only observational equivalence on those probes, not global semantic equivalence. Treat as a promising bounded diagnostic, not a gate pass.
