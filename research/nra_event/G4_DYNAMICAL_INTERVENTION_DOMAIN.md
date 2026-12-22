# G4 second domain: dynamical intervention transfer

## Predeclared question

Can intervention-supported fitting recover a stable one-step transition rule when a latent disturbance confounds an observed control input, and improve prediction in an independently generated interventional test environment?

## Domain and generator

This domain is temporal system identification, distinct in semantics and data structure from the static covariate/target regression experiment in `causal_intervention.py`.

The known generator is:

`s[t+1] = 0.7 s[t] + 1.4 u[t] + 2.0 z[t] + epsilon[t]`

where current state `s[t]` and latent disturbance `z[t]` are independently sampled. In observational transitions, `u[t] = z[t] + small measurement noise`; in intervention transitions, `u[t]` is randomized independently of `z[t]`. The target is the next state. The fitted predictor observes only current state and control, not the latent disturbance. The supported estimator is trained on intervention rows only; observational data are retained for the baseline, not pooled into the identified fit.

## Locked comparison

- Baseline: ordinary least squares fitted only on observational transitions.
- Intervention-supported model: the same OLS estimator fitted on randomized-control transitions only. Pooling the confounded observational rows would reintroduce omitted-variable bias in this generator.
- Test: a separately seeded, fully randomized-control transition set.
- Primary metric: relative held-out interventional RMSE reduction.
- Secondary metric: coefficient recovery against the known transition coefficients.
- Seeds and sample sizes are explicit command/API inputs; the initial regression tests use fixed seeds.
- No model-selection or hyperparameter tuning is performed on the test set.

## Interpretation limits

This is a synthetic system-identification domain, not a real robot, industrial process, physical plant, or general causal-discovery result. It shares a linear estimator with the first domain, so the domain distinction is in the temporal transition task and intervention semantics, not in the estimator family. A third domain must be independently defined and evaluated before G4 can pass. Final G4 evidence must include multi-seed confidence intervals and held-out tasks, not only unit tests.
