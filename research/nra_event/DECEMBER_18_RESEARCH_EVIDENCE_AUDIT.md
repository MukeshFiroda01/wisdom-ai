# December 18 Research Evidence Audit

**Status:** both workflows completed successfully; results below are an audit of the uploaded artifacts, not a claim that NRA passed its evidence gates.  
**Code revision:** `2be0a4baaca70a57d1db9b04f2accb0ccb191dab`  
**Main workflow:** [run 50332421463](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50332421463) — all 52 benchmark/test steps completed successfully.  
**Library-controls workflow:** [run 50332421368](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/50332421368) — all 21 benchmark/test steps completed successfully.  
**Branch:** `research/nra-library-generalization-controls`

This report distinguishes exact recovery, held-out prediction, coverage, runtime, and representation size. The synthetic benchmarks use supplied hypothesis families and/or finite generator classes; they do not establish open-ended discovery, real-world performance, or superiority over general-purpose neural models.

## 1. Stateful learning: new multi-seed results

### Complexity sweep

The new sweep used three seeds, 20 tasks per family per seed, nominal random Mealy state tiers 4/6/8, budgets 4/8/16/32/64, episode length 8, and 100 held-out sequences per task. The aggregate is the median of per-seed task medians; it is not pooled across seeds.

At the 8-state tier and 64 episodes:

| Family | Learner | Median exact recovery | Median build time | Median serialized size |
|---|---|---:|---:|---:|
| Random Mealy | EDSM | 100% | 2.862 ms | 144 bytes |
| Random Mealy | State merging | 100% | 1.297 ms | 144 bytes |
| Random Mealy | Prefix tree | 23% | 0.074 ms | 2,864.5 bytes |
| Modular | EDSM | 100% | 1.281 ms | 78 bytes |
| Modular | State merging | 100% | 0.705 ms | 78 bytes |
| Modular | Prefix tree | 22.5% | 0.073 ms | 2,808.5 bytes |

**Interpretation:** compact state inference generalizes far better than prefix memorization and produces much smaller representations. But the strongest conventional comparator, state merging, matched EDSM's exact recovery at the largest budget while building about 2.2× faster on random 8-state machines. The experiment therefore does not support a claim that our state-merging implementation is more efficient than EDSM.

### Structural robustness

This sweep used three seeds, 8 tasks per configuration per seed, state sizes 4/8, input alphabets 2/3/4, output alphabets 2/4, and budgets 4/16/32. Across the six alphabet combinations, the median exact-recovery rates at budget 32 were:

| Nominal states | Learner | Median of configuration medians | Configuration range | Median build time |
|---|---|---:|---:|---:|
| 4 | EDSM | 100% | 98.5–100% | 2.019 ms |
| 4 | State merging | 95% | 84–100% | 0.950 ms |
| 8 | EDSM | 87.3% | 40.5–100% | 7.310 ms |
| 8 | State merging | 60.3% | 20.5–100% | 3.526 ms |

Larger alphabets materially reduce recovery and raise construction cost. EDSM is more accurate in the aggregate at the 8-state tier, but takes about twice as long to build. These are synthetic deterministic transducers; larger alphabets and noisy/nondeterministic transitions remain untested.

### Incomplete episodes

Training episodes were prefix-truncated while held-out sequences retained the full horizon. At 8 nominal states and budget 64, median exact recovery for EDSM/state-merging was:

- Prefix cap 2: 7% / 7%
- Prefix cap 4: 32% / 29%
- Prefix cap 6: 72.5% / 68%
- Prefix cap 8: 95% / 87%

At 4 states and budget 64, the same EDSM/state-merging rates were 22%/22% at cap 2, 96.5%/88.5% at cap 4, and 100%/100% at caps 6 and 8. More episodes did not compensate for severely truncated observations: at the 8-state tier, increasing budget from 16 to 64 with cap 2 left exact recovery at 7%. The amount of information per episode is a major limiting factor.

## 2. Context-dependent mechanism discovery: important negative result

The multiseed benchmark used three seeds, 12 tasks per family per seed, 500 training examples, and independently generated validation/test sets of 2,000 examples. It compared a global sparse-affine mean, variance-aware baselines, weighted least squares, and a context-gated mean-plus-variance candidate.

### Genuine mean-regime switches

Across all three seeds, the contextual model improved clean-test MAE over the global model by approximately 1.332, 1.338, and 1.337 units. The reported task-bootstrap 95% intervals were positive for all three seeds. The contextual learner abstained on 2, 1, and 1 of the 12 requested tasks, respectively.

This is promising within the benchmark's known sparse-affine, one-threshold family.

### Variance-only controls: false mean-regime discovery

On tasks where the conditional mean did not change, the contextual candidate's clean-test MAE gain over the global model was -0.00173, -0.00161, and -0.00009 across the three seeds. It was worse than the training-only weighted least-squares comparator on every seed (gains of -0.0265, -0.0168, and -0.0196).

Crucially, the contextual candidate still showed positive validation gains over the variance-only model on all three seeds (about 0.087, 0.062, and 0.068). That apparent validation improvement did not translate into clean-mean recovery. The current validation rule therefore does not reliably distinguish a true mean-regime switch from a variance-only change.

A separate validation-size stress test makes the issue more visible. Among variance-only tasks for which a contextual candidate was proposed, the fraction accepted rose from 10/23 (43.5%) with 250 validation examples, to 14/23 (60.9%) with 1,000, and 17/23 (73.9%) with 4,000. On true-switch tasks, 21/21 proposed candidates were accepted at all three sizes. The control false-acceptance pattern is a blocker for any claim of reliable contextual mechanism discovery.

### Gradual transitions

The contextual learner improved clean-test MAE over the global model on accepted gradual-transition tasks (about 0.643–0.663 units across seeds), but abstained on 6, 6, and 4 of 12 tasks. This is a coverage limitation: the result applies to the accepted subset, not all gradual-transition tasks.

### Heavy-tailed correlated-noise stress

The additional single-seed robustness run used standardized Student-t noise (df=3) and correlated context features. It reported positive clean-MAE gain on all 12 true-switch tasks. On variance-only controls, only 2 of 11 accepted tasks had positive clean-MAE gain and mean gain was slightly negative. This agrees with the multiseed warning, but it is one synthetic stress configuration, not broad robustness evidence.

**Decision:** do not treat the current contextual gate as validated. The next iteration must use a predeclared variance-aware null, explicit type-I error control across candidate contexts, and independent task-level calibration. Thresholds must be frozen before the next held-out run.

## 3. Behavior-first and symbolic rule discovery

- **Scalar affine behavior-first benchmark:** 100/100 tasks had exact parameter recovery from six training values; 765/1,000 held-out integer predictions were correct (76.5%). This supports parameter recovery in a supplied scalar affine family, but held-out prediction is not perfect.
- **Piecewise numeric generalization:** 93/100 noiseless two-regime tasks were recovered. On recovered tasks, median exact prediction rate was 96.25% and median MAE was 0.1. A nearest-neighbor baseline achieved 25% median exact rate and 1.7 median MAE. The learner was allowed to reject tasks it could not identify; global-affine metrics were absent because no global-affine tasks were discovered. This is not a comparison against modern symbolic-regression or change-point methods.
- **Multivariable hybrid primitives:** 100/100 noiseless three-variable, one-threshold, two-regime tasks were recovered with 100% median held-out exact rate. The hypothesis family was supplied, so this is bounded family recovery, not open-ended rule invention.
- **Reusable stateful composition:** 16 synthetic composed tasks had 100% median exact recovery through learned components and reuse. However, the compositional path used 512 component-training episodes versus 1,024 direct episodes and received intermediate-symbol supervision. The information budgets are not equivalent; this is evidence that reuse can work in the constructed setting, not a fair sample-efficiency win.

## 4. Compact transformations and finite-state identity discovery

- **Non-commutative transformation composition:** a two-parameter compact affine representation exactly matched explicit permutation and dense-matrix composition in all nine tested combinations (moduli 5/11/23; sequence lengths 32/128/512). At modulus 23 and length 512, measured time was about 0.00040 s for the compact representation, 0.00328 s for explicit permutations, and 1.954 s for dense matrices. This is a strong representation advantage in a known finite transformation family; the timings are machine-dependent and do not imply a general NRA or neural-model speedup.
- **Transformation identity discovery:** for cyclic, dihedral, and non-invertible finite transformation families, generator-table reconstruction produced partitions that exactly agreed with exhaustive evaluation. It used 34 mean oracle queries versus 1,071 exhaustive word-state evaluations (96.8% fewer) and about 0.19 ms reconstruction time in the measured setup. This assumes the complete finite state domain and generator alphabet are known, and trades oracle calls for stored tables; it is not open-ended operator discovery.

## 5. Predictive state updates under a change

The 12-task, 8-dimensional diagonal-affine benchmark introduced one abrupt test-time transition change. Full replay, learned incremental update, and prefix memoization all had the same mean RMSE (0.783). Incremental update required 500 transition evaluations versus 125,250 for full replay; memoization also used 500 but retained 501 states (about 32 KB at float64). The replay comparison is algorithmically useful, but incremental state propagation does not repair a stale transition model.

A post-change oracle baseline had near-zero error but is explicitly an oracle, not a learned method. Predictive correction with per-step observations reduced mean RMSE to about 0.012 at threshold 0.15, but checked all 500 observations. Sparse observation schedules reduced checks while degrading prediction:

| Observation stride | Checks per task | Mean RMSE (threshold 0.15) |
|---:|---:|---:|
| 1 | 500 | 0.012 |
| 5 | 100 | 0.315 |
| 10 | 50 | 0.466 |
| 25 | 20 | 0.641 |
| 50 | 10 | 0.712 |

This is an accuracy/observation-frequency trade-off. No physical sensor energy, communication cost, or hardware FLOPs were measured.

## 6. Evidence status and next work

These experiments provide bounded evidence for compact state representations, finite-family rule recovery, and compositional reuse. They also reveal two substantial limitations: contextual mean discovery still false-accepts variance-only controls, and stateful recovery degrades sharply when episodes are truncated or alphabets grow.

They do **not** establish that NRA outperforms transformers, recurrent networks, established automata-learning systems, modern symbolic regression, or production databases; nor do they establish end-to-end cost reduction or independent reproduction.

Next experiments, in priority order:

1. Repair contextual false discoveries with variance-aware null calibration and multiplicity control; freeze thresholds and test on new task generators.
2. Extend stateful tests to noisy labels, stochastic transitions, hidden observations, larger state/alphabet sizes, and unseen generator families.
3. Compare the symbolic and finite-state methods against strong established libraries at equal information and compute budgets.
4. Measure full costs: data acquisition, discovery, compilation, storage, prediction, updates, maintenance, and break-even reuse at 1/10/100/1,000 tasks.
5. Run an independent implementation and reproduction protocol before making any general superiority claim.

## 7. Artifacts and provenance

The workflow artifacts were retrieved from the completed runs above. Key artifact IDs:

- Stateful complexity sweep: `17246210444`
- Structural robustness: `17245541412`
- Incomplete-episode robustness: `17244887435`
- Residual drift detection: `17244510088`
- Contextual validation scaling and multiseed results: recorded in the main workflow job log for run `50332421463`
- Finite program-library and transformation controls: artifacts `17241829909`, `17242341911`, `17241812795`, `17240814598`

A successful workflow means the scripted runs and uploads completed. It does not mean every hypothesis passed; the negative contextual-control result is retained as a first-class finding.
