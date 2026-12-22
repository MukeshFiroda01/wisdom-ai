# G4 second domain: dynamical intervention transfer

## Predeclared question

Can intervention-supported fitting recover a stable one-step transition rule when a latent disturbance confounds an observed control input, and improve prediction in an independently generated interventional test environment?

## Domain and generator

This domain is temporal system identification, distinct in semantics and data structure from the static covariate/target regression experiment in `causal_intervention.py`.

The known generator is:

`s[t+1] = 0.7 s[t] + 1.4 u[t] + 2.0 z[t] + epsilon[t]`

where current state `s[t]` and latent disturbance `z[t]` are independently sampled. In observational transitions, `u[t] = z[t] + small measurement noise`; in intervention transitions, `u[t]` is randomized independently of `z[t]`. The target is the next state. The fitted predictor observes only current state and control, not the latent disturbance. The supported estimator is trained on intervention rows only; observational data are retained for the baseline, not pooled into the identified fit.

## Locked comparison

- Primary matched baseline: ordinary least squares fitted only on an observational sample with exactly the same number of rows as the intervention training sample.
- Intervention-supported model: the same OLS estimator fitted on randomized-control transitions only, with exactly the same number of training rows as the matched baseline. Pooling the confounded observational rows would reintroduce omitted-variable bias in this generator.
- A 2,000-row observational-only baseline is also retained as a secondary descriptive reference; it is not the primary comparison when intervention sample sizes differ.
- Test: a separately seeded, fully randomized-control transition set.
- Primary metric: relative held-out interventional RMSE reduction versus the sample-size-matched observational-only baseline.
- Secondary diagnostic: comparison against the fixed 2,000-row observational baseline.
- Secondary metric: coefficient recovery against the known transition coefficients.
- Seeds and sample sizes are explicit command/API inputs; the initial regression tests use fixed seeds.
- No model-selection or hyperparameter tuning is performed on the test set.

## Interpretation limits

This is a synthetic system-identification domain, not a real robot, industrial process, physical plant, or general causal-discovery result. It shares a linear estimator with the first domain, so the domain distinction is in the temporal transition task and intervention semantics, not in the estimator family. A third domain must be independently defined and evaluated before G4 can pass. Final G4 evidence must include multi-seed confidence intervals and held-out tasks, not only unit tests.


## Multi-seed confirmation run

The accompanying `benchmark_dynamical_intervention_multiseed.py` evaluates 30 independent seeds at 250, 1,000, and 4,000 randomized transitions, with 2,000 observational transitions and 2,000 separately generated interventional test transitions per seed. For the primary comparison, it additionally fits a same-size observational-only control for each intervention sample size. It reports per-seed matched RMSE reductions, coefficient error, and seed-level bootstrap 95% intervals. The GitHub Actions workflow runs this fixed configuration and uploads the raw JSON artifact. This is still one synthetic temporal domain; the result must not be counted as a G4 pass or as real-world control validation.


## Exploratory first-run result and correction

The first 30-seed run (workflow run 51066274974; artifact 17550432805) reported 43.41% RMSE reduction (seed-bootstrap 95% CI 43.08–43.74%) at 250 intervention rows, 43.66% (43.33–43.98%) at 1,000 rows, and 43.73% (43.40–44.05%) at 4,000 rows. These comparisons used a fixed 2,000-row observational baseline while the intervention model used 250, 1,000, or 4,000 rows. That comparison had unequal training sample sizes and is therefore exploratory, not the confirmatory primary result. The benchmark has been revised to add a sample-size-matched observational-only baseline. The revised 30-seed run must replace the first result for any primary claim.
