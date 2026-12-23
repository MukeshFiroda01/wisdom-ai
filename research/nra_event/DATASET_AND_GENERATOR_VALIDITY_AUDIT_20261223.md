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
