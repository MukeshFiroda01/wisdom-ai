# NRA dataset and generator validity audit

Audit date: 2026-12-23  
Scope: source-level review of the current G1, G2, G4 and G6 benchmark generators, label construction, split logic, verifier assumptions and reported metrics. This is an audit of the code/protocols, not a new benchmark run. No acceptance thresholds or official gate statuses are changed.

## Executive finding

The recent gate experiments are predominantly **synthetic generated datasets**, not independent real-world datasets. Their deterministic seeds and explicit generators make them reproducible, but reproducibility alone does not establish external validity.

One material validity mismatch was found in G1:

- The `smooth_nonlinear` family is described and counted as a null for a discontinuous regime switch.
- The verifier does not test whether the underlying function has a discontinuity or whether the piecewise-affine candidate is the correct conditional model. It tests only whether residual means differ across the proposed split.
- A smooth nonlinear function of the split feature can have different average residuals on the two sides of a threshold. The verifier is therefore expected to reject the null and accept a split, even when there is no discontinuous regime change.
- The observed 100% acceptance in this family is strong evidence that the current verifier cannot distinguish smooth nonlinear dependence from a hard regime switch. It is **not a clean estimate of the type-I error for the narrower hard-switch null**. It remains a valid adversarial misspecification result.

This does not make the other G1 results disappear: the variance-only, correlated-variance, heavy-tail and high-dimensional families still show false accepts above the frozen 1% floor. But their statistical calibration also needs dedicated checks.

## 1. G1 contextual sparse-affine discovery

### Generator properties verified in source

- 12 Gaussian input features in the alternative-null matrix.
- Feature pairs `x5 = 0.95*x0 + sqrt(1-0.95^2)*noise` and `x6 = 0.90*x1 + sqrt(1-0.90^2)*noise`.
- True-switch mean uses one affine function for `x0 <= 0` and a different affine function for `x0 > 0`.
- Candidate discovery searches a context feature and a threshold; each region is fit with a sparse affine model with at most two input features.
- Candidate selection uses the training sample. The verifier uses a separately generated validation sample. This is a sound separation against direct train/validation reuse, subject to the verifier's null assumptions.
- The alternative-null matrix uses 500 training rows and 2,000 validation rows/task; alpha is 0.05.
- The heavy-tail true-switch audit uses standardized Student-t noise with df=3 and a separate correlated context feature.
- Inputs are synthetic iid Gaussian covariates; these are controlled stress tests, not representative empirical distributions.

### Confirmed issue A — smooth nonlinear null is mismatched to the verifier

The generator sets `y = base + 0.35*tanh(1.5*x0) + noise` for `smooth_nonlinear`. The verifier fits a global sparse-affine baseline and tests a two-sided Welch difference between residual means below and above the selected threshold. It does not test continuity, a derivative discontinuity, a discontinuous jump, or held-out superiority of the full piecewise model over a smooth nonlinear alternative.

Because `tanh(1.5*x0)` is monotonic, its conditional average differs on the two sides of a split around zero. Thus the residual-mean test has a non-zero population target under this family. With 2,000 validation observations, rejection is expected. Calling this a null for “any residual mean difference” is incorrect; it is a null only for “no hard discontinuity,” which this verifier does not test.

**Required correction:** retain this family but relabel it as a *smooth nonlinear misspecification/adversarial control*. Do not combine it into the formal Type-I error estimate for the residual-mean test. Add a distinct verifier that tests hard-switch structure against a smooth nonlinear model on untouched validation data (for example, compare a predeclared smooth basis/GAM-style model against a piecewise model using held-out predictive log score or squared error, plus a continuity/jump test). Predeclare the smooth basis and complexity so the control cannot be tuned after seeing outcomes.

### Confirmed issue B — the verifier tests a weaker property than full mechanism validity

`verify_contextual_mean_change` tests only a residual mean difference across a selected feature/threshold. It does not verify that:
- both regional affine maps have the correct supports;
- the candidate predicts materially better than a smooth/non-switching alternative;
- the fitted threshold corresponds to a true discontinuity;
- residual means are calibrated after all omitted-feature effects.

A significant residual mean difference is evidence of a difference in conditional residual location across that split, not proof that the proposed full piecewise mechanism is true.

**Required correction:** report three separate outcomes: (1) held-out residual-mean difference, (2) held-out predictive comparison against global affine and smooth nonlinear alternatives, and (3) exact full-mechanism recovery against generator truth. Never label (1) alone as mechanism verification.

### Confirmed issue C — heavy-tail calibration is not established by using Welch's t statistic

The heavy-tail generators use Student-t(df=3) noise. This distribution has finite variance but an infinite fourth moment. The Welch-Satterthwaite reference distribution is an approximation; using it does not automatically guarantee a 5% false-positive rate under heavy tails, heteroskedasticity and estimated baseline residuals.

**Required correction:** run a null calibration suite with at least 10,000 independently generated null tasks per family at each declared sample size. Report empirical rejection rates and binomial/seed-cluster intervals at alpha 0.05. Compare Welch with a predeclared heteroskedasticity-robust bootstrap or wild-bootstrap test and a studentized permutation diagnostic where valid. Do not tune alpha on the same data used for confirmation.

### Confirmed issue D — highly correlated context features create an identifiability stress case

The true-switch generator correlates the true gate feature `x0` with proxy feature `x5` at rho=0.95. This is a legitimate difficult condition, but exact feature recovery depends on whether the finite sample can distinguish the two. At rho=1 the features would be observationally indistinguishable; near 1 the problem can be poorly conditioned.

**Required correction:** add a predeclared identifiability sweep rho = 0, 0.5, 0.8, 0.95, 0.99 and a separate rho=1 non-identifiable control. Report exact feature recovery, predictive equivalence, ambiguity/abstention and coefficient recovery separately. Do not treat the rho=1 control as a discoverable exact-feature task.

### Other G1 checks / limitations

- The alternative-null generator uses separate calls to the PRNG for training and validation samples, so there is no direct row reuse. Preserve this separation.
- The high-dimensional stress family has 12 dimensions and a maximum of two affine features. It is a useful bounded stress case, not broad high-dimensional coverage.
- Candidate search considers many context-feature/threshold partitions. The independent validation set avoids reusing training data for the final test, but null calibration must still account for global-model misspecification and the fact that the selected candidate is evaluated by a particular residual statistic.
- The reported false-acceptance denominator is tested proposals. Keep it distinct from all requested tasks; report proposal coverage, abstentions and unavailable p-values beside it.
- The 210-shard six-family mixture is a deliberately constructed stress mixture. Its 11.22% pooled rate is not a universal deployment FDR.

## 2. G2 cross-task program-library generalization

### Generator and split checks

- The DSL vocabulary is supplied and contains nine primitive operators.
- There are three fixed two-operator motifs and six fixed tail operators; each task is a motif plus a tail.
- Eighteen motif/tail pairings exist. Twelve are training pairings; six pairings are held out, while every motif and every tail remains represented in training.
- Each task uses six demonstration examples; held-out input/output examples are generated separately from a different seed range.
- The shared library is selected using training tasks only; held-out compositions do not enter macro selection.
- This is a valid bounded compositional generalization experiment, but it tests new pairings of known operators—not discovery of unseen operators or open-world primitives.

### Limitations

- All tasks are deterministic, synthetic list transformations with exact labels and no measurement noise.
- The benchmark does not use real code tasks, program synthesis corpora, human demonstrations, or external task distributions.
- The direct-depth-3 and library-depth-2 comparison is useful for testing macro reuse, but conclusions are limited to the fixed operator grammar and motif/tail distribution.

**Required correction:** retain this as the bounded DSL benchmark. Add at least one independently sourced public program-synthesis benchmark or a separately generated grammar with held-out primitive families, versioned source data and license/provenance. Do not call the existing result open-world generalization.

## 3. G4 intervention and FSM domains

### Temporal system identification

The generator is a one-step scalar linear equation:
`s[t+1] = 0.7*s[t] + 1.4*u[t] + 2.0*z[t] + epsilon`.
Observational controls are generated as `u=z+small_noise`; intervention controls are sampled independently of latent disturbance. Test data are independently generated under intervention. This is a coherent controlled demonstration of confounding and intervention-supported coefficient identification.

Limitations: one known linear equation, fully observed current state/control, one latent disturbance, OLS as the learner, no nonlinear or multi-step dynamics, no model discovery beyond a fixed two-feature linear form. The RMSE benefit is evidence for this particular intervention design, not general causal discovery or a shared NRA mechanism.

### Dispatch-policy learning

Two synthetic servers have linear expected costs; historical assignment depends on latent difficulty and job size, while intervention assignment is randomized. The policy sees job size only. The test metric uses the known conditional expected costs, correctly marginalizing the independent latent difficulty.

Limitations: two arms, linear cost functions, known generator, fixed OLS arm regressions, and no real scheduling data. The result validates a small causal policy-learning example, not a general learned primitive.

### Equal-supervision FSM control

The generator composes binary deterministic Mealy machines. Both routes receive intermediate and final information after the equal-supervision control, and the total training episode/event-symbol budget is matched. The direct route encodes the two labels jointly as a four-valued output; the compositional route learns the two components separately and composes them.

This is a meaningful matched-information comparison, but the two learners have different inductive biases and output encodings. That is the intended algorithmic comparison, not evidence that the data are corrupted. Keep label encoding, episode counts, symbol counts and per-task budgets visible.

**Required correction for G4:** use these as separate synthetic task-family studies, then implement one unchanged discovery/reuse method across all domains. Add at least one externally sourced domain dataset or benchmark and independent test generation. Keep causal/intervention labels and all latent-variable roles explicit.

## 4. G6 stateful robustness

### Generator and split checks

- The principal experiments generate deterministic four-state binary Mealy machines, with reachability/minimization in the generator.
- Training and held-out input sequences are generated from separate random streams; all learners receive the same traces and are evaluated on the same held-out sequences.
- The primary same-horizon protocol uses eight-symbol sequences for training and held-out evaluation. This is fair for the prefix-tree memorization baseline, but it is not long-horizon extrapolation.
- Noise is injected into training outputs; held-out outputs are clean. This measures recovery of the clean underlying machine under noisy demonstrations.
- The repetition/diversity sweep fixes 16 raw episodes / 128 event symbols while changing the number of unique input sequences. This is an intentional acquisition-diversity manipulation, not a data-budget mismatch.
- Majority-denoised learners receive compressed traces (e.g. 2, 4, 8 or 16 unique traces), while raw learners receive all 16 observations. This is the denoising intervention and must remain explicit.

### Limitations / checks

- Synthetic binary machines are a narrow family; they do not represent continuous control, noisy real sensors, large alphabets, asynchronous events or nonstationary systems.
- For even repetition factors, majority ties are resolved using the first observation. This avoids a fixed class-1 preference but gives the first observation special influence. Add a predeclared tie-abstention or randomized tie-breaking sensitivity analysis.
- Prefix-tree fitting can reject contradictory noisy traces; the benchmark records rejected fits as zero exact/defined rate. Report rejection counts separately, as already done, and do not hide them.
- Exact sequence accuracy and event coverage should both be reported; exact sequence match is deliberately strict and can fall sharply when a single event is wrong.

**Required correction:** keep these synthetic stress tests, add a second generator family with larger state/alphabet sizes and a public event-sequence benchmark with provenance/licensing. Add an explicit tie-policy sensitivity check and longer-horizon tests as separate experiments.

## 5. Dataset provenance and external validity

The gate-critical experiments reviewed here are generated from source-code simulators. They are reproducible synthetic datasets, not independently collected real-world datasets. This is appropriate for controlled mechanism tests, but the claims must remain bounded.

For every future empirical dataset, record:
- original source URL/citation, dataset version and retrieval date;
- license and allowed use;
- subject/entity/group identifiers and potential duplicate records;
- train/validation/test split construction and whether groups/time are kept disjoint;
- feature and label definitions, missingness, outliers and preprocessing;
- target leakage checks and all normalization/imputation fit boundaries;
- exact sample counts before and after filtering;
- immutable checksums for raw and processed files.

No real-world dataset should be introduced into a primary gate after looking at its outcomes without registering the hypothesis, split, metric and baseline first.

## 6. Recommended audit sequence before accepting new gate conclusions

1. Freeze current code, generator versions, seeds and acceptance criteria; do not rewrite history or overwrite prior artifacts.
2. Correct the interpretation of the smooth-nonlinear control and build a continuity-aware verifier as a separate experiment.
3. Calibrate the G1 verifier under true nulls across Gaussian, Student-t(df=3), contamination, heteroskedastic and correlated-feature conditions.
4. Run the G1 context-correlation identifiability sweep, including an explicitly impossible rho=1 case.
5. Re-run G1 on untouched confirmation seeds after the verifier and generator protocol are frozen.
6. Audit G2's bounded grammar claim separately from open-world primitive discovery.
7. Add public external datasets to G2/G4/G6 as secondary validation, preserving the existing synthetic benchmark suite.
8. Recompute confidence intervals at the independent seed/task level; never treat rows from the same generated task as independent replications.
9. Publish all rejected fits, abstentions, unavailable tests, missing shards and exclusions.
10. Keep gate statuses unchanged until the original frozen criteria are met on valid, predeclared evidence.

## Conclusion

There is no evidence from this source review that the raw synthetic data files are corrupted. The main issue found is **construct/measurement validity in G1**: the smooth-nonlinear “null” does not match what the verifier tests. Other benchmarks are reproducible but narrow synthetic task families. We should fix the verifier/interpretation and expand external validation before drawing broad conclusions about NRA.


## 3. G3 bounded composition — dataset and claim validity

### What the current evidence represents

The recorded G3 pass is explicitly bounded to the supplied nine-operator DSL. The task data are generated compositions, not a sampled external corpus. The system is tested on unseen compositions within a known vocabulary and bounded depth range (2–5).

This is a legitimate controlled test of compositional execution under a known grammar. It is not a test of whether the system can invent unknown primitive semantics, discover a new language, or transfer to arbitrary domains.

### Dataset risks and required checks

- **Grammar coverage:** publish the exact operator list, type signatures, preconditions, postconditions and implementation hashes with every artifact. A hidden or undocumented operator capability would invalidate the interpretation.
- **Task distribution:** report the frequency of every operator, composition depth, repeated motifs, commutative/identity cases and degenerate programs. Ensure held-out tasks are not duplicates or semantically equivalent to training tasks unless that is an intentional control.
- **Semantic equivalence:** different programs can implement the same function. Report both syntactic novelty and semantic novelty, and do not count a syntactically unseen program as a genuinely unseen task if it is behaviorally equivalent to a training program over the declared domain.
- **Input coverage:** test edge values, empty/singleton inputs where valid, duplicates, negative values, overflow boundaries and length variation. Random integer lists from a narrow range are not a substitute for boundary tests.
- **Fairness:** both methods must receive the same primitive implementations, demonstrations, input/output labels, time/memory budget and held-out test inputs. Charge library construction and primitive serialization to the library method.
- **Search budget:** report the full number of candidates, primitive executions, cache hits/misses, peak RSS, wall time and timeout failures. Candidate count alone is not compute cost.
- **Oracle leakage:** generator truth may be used to score outputs, but must not be available to discovery, selection or stopping criteria.

### Required additional experiment

Retain the bounded nine-operator pass as a bounded result. Add a second grammar whose primitive families are held out entirely, and a public program-synthesis benchmark with a pinned source/version/license and locked test set. A new grammar must be selected before test outcomes are seen. Report unsupported types and tasks as coverage failures, not exclusions.

## 4. G5 active-query cost — source-level data audit

### Verified protocol

The cost-sensitivity wrapper generates targets by sampling depth-two programs from the known nine-operator list-transformation DSL. For each task, it creates disjoint train, query, signature-probe and held-out input pools from unique integer sequences (length 3–7, values −9 to 9). The confirmatory wrapper uses two demonstrations, 40 query-pool inputs, 16 independent signature probes and 100 held-out inputs per task. It compares active, fixed-order, behavior-uniform and MDL-behavior query strategies across 30 seeds and 100 tasks per seed.

The generator uses the same hidden target and disjoint input sets for all policies on a task. The signature probes are separate from the held-out set. The held-out labels are generated from the hidden program and used only after synthesis to score the result. These are positive design features.

### Limitations and possible bias

- The hidden target distribution is uniform sampling of depth-two operator sequences from the known DSL. It does not cover deeper programs, unknown operators, noisy demonstrations, real user tasks or distribution shift.
- The query pool is finite (40 inputs). “Resolved” means indistinguishable within this finite pool, not globally identified. The separate 100-input held-out check is stronger, but still finite.
- The held-out accuracy metric is task-level exactness: one wrong held-out input makes the whole task incorrect. Keep this distinct from per-example accuracy and coverage.
- All strategies use the same finite query pool and training examples. Behavior-normalized strategies additionally evaluate candidate signatures on 16 unlabeled probe inputs; these are extra computation, not extra oracle labels. Their cost must remain included.
- The local runtime is measured inside the synthesis call and includes the query strategy's search/evaluation work, but excludes task generation and external oracle latency. Nonzero oracle-latency rows are modeled scenarios, not measured external service costs.
- The fixed-order baseline is a simple control, not a proof of superiority over every query-selection strategy. Report all four policies and preserve the query-pool ordering protocol.
- The generated operator library includes ordinary Python callables. This is a software microbenchmark; runtime results depend on interpreter, hardware, implementation details and operator costs.

### Required additional experiment

Run depth 1–5 targets, expand input ranges and lengths, include adversarially chosen observationally equivalent programs, add noisy oracles, and test a second operator grammar. Measure actual remote-oracle latency only where an actual service is used; otherwise label all such results as modeled. Include full discovery/setup/serialization/reuse costs and a stronger query-selection baseline. The current G5 result remains a bounded synthetic cost comparison.

## 5. G7 reproducibility and evidence provenance

G7 has no conventional dataset generator of its own. Its input is the complete evidence package from the other gates: pinned source revisions, task generators, seeds, raw artifacts, environment manifests and analysis code.

### Confirmed strengths

- The reproduction guide pins benchmark commits, seed lists, commands and acceptance thresholds.
- Environment capture records runtime/platform and numerical-library details.
- Existing workflows archive machine-readable results, allowing the reported figures to be inspected.
- The guide explicitly distinguishes same-author CI reruns from independent reproduction.

### Remaining validity risks

- A pinned synthetic generator is reproducible but does not make its task distribution representative of the real world.
- Python/NumPy/SciPy versions and CPU model are not a complete environment lock. BLAS threading, OS/container image, compiler, native libraries, dependency transitive versions and CPU frequency/load can affect performance comparisons.
- Independent reproduction must begin from raw generator inputs or exact benchmark commands, not from a copied aggregate alone.
- The external group must not share the original implementation environment or tune parameters against the reported result.
- A ±20% comparison needs a metric-specific definition. Relative error is undefined or unstable near zero; predeclare absolute tolerances for near-zero quantities and compare confidence intervals, not only point estimates.
- Independent groups should reproduce both positive and negative findings, including failed tasks, abstentions and timeouts.

### Required additional experiment

Obtain at least one external group (preferably two) to reproduce a frozen subset of G1, G2, G4, G5 and G6. Supply raw artifacts, checksums, exact commands and a report template. G7 remains open until external reproduction is complete and within the frozen tolerance.

## 6. Cross-gate dataset integrity matrix

| Gate | Data class | Source provenance | Main validity concern | Current assessment |
|---|---|---|---|---|
| G1 | Synthetic Gaussian, correlated, heteroskedastic, nonlinear and heavy-tail tasks | In-repository generators and fixed seeds | Smooth-null/verifier mismatch; test calibration; identifiability under correlated features | Material measurement issue confirmed; revalidation required |
| G2 | Synthetic list-transformation programs | Supplied nine-operator DSL | Known grammar and narrow motif/tail distribution; failed selector generalization | Valid bounded benchmark, not open-world |
| G3 | Synthetic bounded compositions | Supplied nine-operator DSL | Semantic duplicates, edge-case coverage, and grammar dependence | Bounded pass only; external validity absent |
| G4 | Synthetic FSM, temporal linear system and dispatch tasks | Separate in-repository generators | Different algorithms across domains; supervision/inductive-bias differences; no external domain data | Promising task-specific results; no shared mechanism proven |
| G5 | Synthetic depth-two programs and finite query pools | Supplied nine-operator DSL | Finite-pool identification and modeled oracle latency | Useful bounded microbenchmark; no real workload validation |
| G6 | Synthetic deterministic Mealy machines with injected output noise | In-repository generators and seeds | Narrow state/alphabet families; tie policy; horizon and acquisition design | Controlled stress tests; broader external validity absent |
| G7 | Reproduction artifacts and environment manifests | Pinned repository commits and CI | No independent external reproduction; incomplete environment lock | Open |

## 7. Data-quality issues versus algorithm failures

Do not classify every poor score as a dataset defect. Use this decision rule:

1. If the generator truth, labels or split are wrong, classify the run as **invalid evidence** and repair the dataset/protocol.
2. If the generator and labels are correct but the metric tests a different property, classify it as a **measurement-validity defect**.
3. If the task is valid but the baseline receives different information or budget, classify it as a **comparison-validity defect**.
4. If all three are valid and NRA misses the frozen floor, classify it as an **algorithmic failure on that declared task distribution**.
5. If the synthetic benchmark is internally valid but external performance is unknown, classify it as **bounded synthetic evidence**, not success or failure in real-world deployment.

Current findings:
- G1 has at least one confirmed measurement-validity defect.
- G2, G3 and G5 are bounded known-DSL synthetic experiments; their main issue is scope/external validity, not demonstrated file corruption.
- G4 has meaningful matched-supervision controls, but the domains use different algorithms and do not establish one shared mechanism.
- G6 is a controlled synthetic robustness family with limited coverage of machine complexity and noise/acquisition patterns.
- G7 lacks independent external reproduction.
- No source-level evidence in this audit establishes that the underlying raw synthetic datasets are corrupted. This audit does not yet certify every generator implementation, every random seed, or every stored artifact byte-for-byte.

## 8. Revised execution order for all gates

1. **Freeze evidence:** preserve all existing source SHAs, raw artifacts and gate results.
2. **G1 repair:** correct the null taxonomy, add a continuity-aware verifier, calibrate null rejection under each noise/covariance family, and perform the context-correlation identifiability sweep.
3. **G2/G3 grammar audit:** publish exact DSL signatures; test semantic duplicates, boundary inputs and held-out primitive families; separate G2 library selection from G3 bounded composition.
4. **G4 common-mechanism test:** one frozen domain-neutral discovery/reuse implementation, unchanged across FSM, temporal and dispatch adapters; equal supervision, matched budgets and full cost accounting.
5. **G5 expanded workload:** deeper programs, second grammar, noisy oracle and actual measured oracle costs where applicable.
6. **G6 expanded generators:** larger state and alphabet families, independent tie-policy analysis, longer-horizon extrapolation, partial observations and an external event-sequence dataset.
7. **G7 external reproduction:** independent group(s), frozen commit and artifact checksums, exact reproduction tolerance.
8. Only after each corrected protocol is frozen, run fresh confirmation seeds and compare with the original acceptance floors. Do not retroactively reclassify earlier runs or delete negative evidence.

## Final cross-gate conclusion

The available source review does **not** show that all NRA datasets are corrupted. It shows that most are researcher-authored synthetic datasets, so their conclusions are necessarily bounded. G1 has a specific mismatch between a smooth nonlinear control and a residual-mean verifier. G2/G3/G5 use a known toy DSL; G4 uses three different synthetic methods rather than one common mechanism; G6 uses narrow synthetic automata; G7 has no external reproduction yet.

The right response is not to discard all scores or to blame every failure on the datasets. It is to repair the confirmed measurement defect, independently validate the generators and labels, broaden the task distributions, and then rerun the frozen gates. Until that is done, the existing results are useful falsification evidence within their stated synthetic scope—not a final verdict on NRA's real-world potential.


## 9. Follow-up G1 source check — negative-control coverage

A separate source inspection of `benchmark_contextual_negative_controls.py` found a second smooth-control design, distinct from the tanh family described above:

- `smooth_nonlinear_no_gate`: `clean = sin(1.25*x1) + 0.35*x2**2`; the proposed context feature is not used in the clean data-generating function.
- `linear_heteroscedastic_noise`: the clean conditional mean is linear and fixed, while the noise scale changes with `x0).
- Both controls use 220 training rows and 100 held-out rows per task.
- The script's default is only **3 tasks per family**. That default is a smoke-test setting, not adequate evidence for a stable false-discovery-rate estimate. Any report using this script must record the actual `--tasks` value and show task-level intervals; the default output should not be promoted as confirmatory evidence.

This source check does not invalidate the separate 94/94 smooth-control result in the alternative-null matrix. It establishes that the repository contains multiple distinct smooth/non-switch controls, which must not be pooled under one family label without recording their exact equations, feature roles, sample sizes and task counts.

### New executable characterization

PR #52 adds `tests/research/test_nra_event_g1_construct_validity.py` on a clean one-file branch. It checks (a) continuity of a smooth tanh function at the proposed threshold, (b) a nonzero jump for a hard step, and (c) that the current residual-mean verifier nevertheless accepts the smooth tanh control. The third test deliberately characterizes the known limitation; it is not a fix and must be replaced when a continuity-aware verifier is implemented.

No new G1 benchmark result or gate pass is claimed by these source-level checks.


## 10. Follow-up G6 train/test sequence overlap audit

A closer inspection of `benchmark_stateful_sample_efficiency.py` found that its machine RNG and episode-input RNG are independent, but **training and held-out input sequences are not generated from disjoint pools**. The same `data_rng` is consumed first for training episodes and then for held-out sequences. Both are sampled with replacement.

For the default binary alphabet and eight-symbol horizon, the input space has only (2^8=256) sequences. At a 32-episode training budget and 100 held-out sequences, repeated train/test sequences are expected. This means:
- the current benchmark is an IID-with-replacement sequence evaluation, not a strict unseen-sequence evaluation;
- a prefix-tree baseline can encounter exact sequence repeats in its test set, so the measured result mixes memorization/repeated-input coverage with generalization to unseen sequences;
- independent RNG streams alone do not guarantee disjoint train/test examples.

This is a split-definition issue, not proof that the labels are wrong or that the entire G6 result is unusable. Preserve the existing IID result under that label. Add a paired strict-disjoint evaluation and report both protocols separately. If requested train+test unique sequences exceed the finite input space, fail explicitly rather than silently reusing inputs.

### Cross-gate source checks added

A new characterization suite is being added in `tests/research/test_nra_crossgate_split_characterization.py`:
- G2: confirms task examples are unique/disjoint and every motif/tail component remains represented in training while pairings are held out.
- G5: confirms the generated unique pool is sliced into disjoint train/query/probe/held-out subsets.
- G6: records that the current with-replacement protocol can produce exact train/test sequence overlap, and tests a separate strict-disjoint sampler.
- A new `sequence_split.py` helper implements the strict-disjoint protocol without changing the original G6 benchmark.

These are executable source/protocol checks, not new performance results. CI must pass before treating the new test suite as verified.


### G6 strict-disjoint benchmark implementation added

The G6 sample-efficiency benchmark now has an optional `disjoint_sequences=True` / CLI `--disjoint-sequences` mode on the cross-gate validation branch. The default remains the original IID-with-replacement protocol so prior results are not silently rewritten.

The strict mode:
- samples `max(budgets)` unique training sequences and a separate unique held-out set from the same finite binary sequence space;
- guarantees zero exact sequence overlap by construction;
- requires equal train/test horizons for this strict protocol;
- raises a clear error if the requested unique sequence count exceeds (2^L);
- records the split protocol and per-task overlap count in the machine-readable result, including learner-rejected fits.

Suggested paired protocol for the default binary, length-8 setting:
- IID: `python -m research.nra_event.benchmark_stateful_sample_efficiency --tasks 30 --budgets 4 8 16 32 64 128 --train-length 8 --test-sequences 100 --seed 20261217`
- Strict disjoint: same command with `--disjoint-sequences`.

These are two distinct evaluation estimands. Compare them side-by-side; do not replace the original IID result or combine their rows. The strict-disjoint mode is implemented and has integration tests, but its full benchmark has not yet been run or validated by CI.


## 11. G1 boundary-jump diagnostic prototype

A separate G1 diagnostic prototype has been added on its own branch/PR. It uses the training-selected feature and threshold, then fits separate local quadratic regressions in fixed left/right validation windows. The gate coordinate and its square are included in each local regression, along with centered nuisance covariates; the difference between fitted boundary limits is estimated with HC3 robust covariance.

The prototype is deliberately labelled **uncalibrated**. It is intended to distinguish a smooth local trend from a hard level jump more directly than the existing residual-mean test. It is not yet a valid replacement gate:
- empirical type-I error is unknown;
- bandwidth sensitivity and threshold-selection effects are not calibrated;
- multiple comparisons and correlated gate features remain unresolved;
- heavy-tail and heteroskedastic calibration remains outstanding.

The new deterministic tests compare a continuous tanh control with a hard step and verify abstention for insufficient local samples. CI is pending. Even if these tests pass, the prototype must not be used for G1 acceptance until the predeclared null calibration reaches at least 10,000 independent tasks per condition and the false-acceptance floor is met with the required uncertainty bound.


## 12. G7 reproduction-manifest validation tooling

A separate G7 tooling PR adds a manifest validator that checks:
- gate identifier and pinned code/generator commit hashes;
- synthetic generator provenance or external dataset source, version, license and checksum;
- unique seeds, sample counts, split description and explicit leakage checks;
- declared metrics, baselines and thresholds;
- Python, OS, CPU, NumPy, SciPy and BLAS metadata;
- artifact existence and SHA-256 equality, rejecting paths that escape the manifest directory.

Unit tests cover a valid synthetic manifest, changed artifact bytes, duplicate seeds, missing BLAS metadata, path traversal and incomplete external-dataset provenance. This validates evidence-package completeness only. It does not create an external reproducer or count as G7 independent reproduction. CI is pending.


## 13. G4 multi-seed artifact verification

I retrieved and inspected the raw JSON artifacts from the completed G4 workflows rather than relying only on PR descriptions. The following are confirmed synthetic benchmark results, not real-world validation.

### Temporal intervention domain — PR #27

- 30 independent seeds; 2,000 observational transitions; 2,000 independently generated randomized-control test transitions.
- Intervention sample sizes: 250, 1,000 and 4,000.
- Primary comparison: same-size observational-only OLS versus intervention-only OLS; 10,000 seed-bootstrap replicates.
- Matched relative interventional RMSE reduction:
  - 250 rows: 43.485%, 95% seed-bootstrap CI 43.117–43.853%.
  - 1,000 rows: 43.609%, CI 43.246–43.954%.
  - 4,000 rows: 43.645%, CI 43.289–43.978%.
- Mean coefficient L2 error declines from 0.1421 at 250 intervention rows to 0.0654 at 1,000 and 0.0364 at 4,000.
- Raw artifact: `nra-g4-dynamical-intervention-30-seed`, SHA-256 `7413ea0b14cf63b7489e67454c06c923420a1ee085acf2d8073c29be12d279bc`.

The artifact also includes an unequal-training-size comparison. Use the sample-matched comparison as primary; the unequal-size comparison is descriptive only.

### Dispatch-policy domain — PR #31 / artifact fix PR #37

- 30 independent seeds; 5,000 held-out jobs per seed/condition; 10,000 seed-bootstrap replicates.
- Matched observational training sizes and randomized intervention assignments at 250, 1,000 and 4,000.
- Relative held-out expected-regret reduction:
  - 250 assignments: 92.120%, 95% seed-bootstrap CI 86.749–96.578%.
  - 1,000 assignments: 98.583%, CI 97.933–99.144%.
  - 4,000 assignments: 99.583%, CI 99.394–99.745%.
- All 30 seeds show positive improvement at each sample size.
- Raw artifact: `nra-g4-intervention-policy-30-seed`, SHA-256 `c8176b3af2fdbcc76487a08fa7fc289675ec033a3725411bb4740d5c56c182da`.

This is a synthetic two-server decision-policy task; it is not production scheduling evidence.

### Finite-state composition domain — PR #45 and corrected supervision PR #50

The earlier matched-episode experiment still gave the compositional learner intermediate-symbol labels that direct learners did not receive. Treat that comparison as supervision-confounded. The corrected PR #50 experiment gives the direct route both intermediate and final output information encoded jointly, while matching total episode and event-symbol counts.

Corrected equal-supervision results, 30 seeds and 10,000 seed-bootstrap replicates:
- Compositional reuse: 100.000% exact sequence rate (95% CI 100–100%) and 100.000% exact composed-task rate (CI 100–100%).
- Direct RPNI-style learner: 96.252% exact sequence rate (CI 94.748–97.531%) and 85.000% exact composed-task rate (CI 80.208–89.375%).
- Direct EDSM-inspired learner: 98.042% exact sequence rate (CI 96.933–98.883%) and 90.417% exact composed-task rate (CI 86.875–93.542%).
- Paired compositional-minus-RPNI deltas: +3.748 percentage points in exact sequence rate (CI +2.483 to +5.200) and +15.000 points in exact composed-task rate (CI +10.625 to +19.792).
- Paired compositional-minus-EDSM deltas: +1.958 points in exact sequence rate (CI +1.108 to +3.096) and +9.583 points in exact composed-task rate (CI +6.667 to +12.917).
- Raw artifact: `nra-g4-equal-supervision-control`, SHA-256 `b48c5200e8d09fa832d40912d716e4782a615a8f497c123fd3889a90d4cc24ec`.

This is a synthetic binary Mealy-machine task. The two routes receive both information channels, but use different label encodings and inductive biases. The result supports this bounded finite-state comparison only.

### G4 decision after artifact inspection

The temporal and dispatch domains both use linear estimation via least squares (the dispatch model fits separate per-server cost functions); they are distinct synthetic application/data-generating domains, but not independent learning paradigms. The finite-state experiment uses a different structural-learning family and now has an equal-supervision control. Even with these three/four task families, the repository has not demonstrated one unchanged NRA discovery/reuse mechanism transferred across three independent domains under a common protocol. No external real-world domain benchmark has been completed.

Therefore G4 remains **open / not passed**. The results above should be preserved as positive bounded evidence, while the shared-mechanism and external-validity gaps remain explicit.


## 14. G1 calibration harness and G6 strict-disjoint multi-seed sweep — 2026-12-23

### G1 calibration harness (PR #56)
A separate calibration module now evaluates the full training-time contextual candidate selection followed by independent validation-time boundary testing. It predeclares seven null families and reports each family separately, including per-bandwidth and any-bandwidth false acceptance, Wilson intervals, discovery coverage and abstention counts. The PR workflow uses a bounded smoke run; a manual workflow dispatch supports 10,000 tasks per family. This is implementation only: the full calibration has not been executed and no G1 result changes.

### G6 strict-disjoint sweep (PR #55)
A separate multi-seed sweep now invokes the existing stateful learner benchmark with strict unique/disjoint input sequences across two state-complexity tiers and five budgets. It preserves seed-level summaries and aggregates across seeds without pooling task rows. The workflow uploads the strict-disjoint artifact independently of the existing IID result. The full run is queued/pending; no strict-disjoint accuracy result is yet available.

These additions do not alter the frozen seven-gate thresholds or official status.
