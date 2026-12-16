# Noisy Sparse Mechanism Identification

## Question

Can a sparse affine mechanism still be recovered when observations contain noise
and some input coordinates are strongly correlated?

## Method

This experiment adds a conventional statistical method:

- Enumerate feature supports up to a configured maximum size.
- Fit each support with least squares.
- Score fits using Bayesian Information Criterion (BIC).
- Abstain if a distinct support is within a configurable BIC margin of the best.
- Evaluate support recovery and held-out prediction error.

This is not a new optimizer or learning theory. It tests identifiability and
compact mechanism recovery under measurement noise.

## Benchmark design

The benchmark uses synthetic 8-dimensional inputs and a known target:

`y = 1.5 + 2.0 x_1 - 0.7 x_4 + noise`

A distractor feature is correlated with `x_1` at levels 0, 0.9, and 0.99.
Noise standard deviations are 0.01, 0.05, 0.2, and 0.5. Each task uses
240 training and 100 held-out examples. The dense baseline fits all input
coordinates using least squares.

Reported metrics:
- Exact support recovery count.
- Abstention count.
- Held-out RMSE when the sparse model is accepted.
- Dense baseline held-out RMSE.

## Local 100-task-per-condition simulation

The following results came from a local simulation using the same BIC selection
logic and fixed seed. These are exploratory local results; the repository CI
benchmark remains the reproducible project check.

| Correlation with active feature | Noise std | Exact support recovery | Abstained | Incorrect accepted support | Sparse RMSE | Dense RMSE |
|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 0.01 | 75/100 | 24 | 1 | 0.0010 | 0.0018 |
| 0.00 | 0.05 | 66/100 | 30 | 4 | 0.0056 | 0.0096 |
| 0.00 | 0.20 | 70/100 | 28 | 2 | 0.0226 | 0.0388 |
| 0.00 | 0.50 | 64/100 | 33 | 3 | 0.0520 | 0.0946 |
| 0.90 | 0.01 | 75/100 | 21 | 4 | 0.0011 | 0.0019 |
| 0.90 | 0.05 | 65/100 | 30 | 5 | 0.0054 | 0.0096 |
| 0.90 | 0.20 | 67/100 | 30 | 3 | 0.0211 | 0.0383 |
| 0.90 | 0.50 | 67/100 | 28 | 5 | 0.0585 | 0.0950 |
| 0.99 | 0.01 | 63/100 | 31 | 6 | 0.0012 | 0.0020 |
| 0.99 | 0.05 | 54/100 | 41 | 5 | 0.0055 | 0.0098 |
| 0.99 | 0.20 | 66/100 | 27 | 7 | 0.0226 | 0.0385 |
| 0.99 | 0.50 | 64/100 | 31 | 5 | 0.0561 | 0.0992 |

RMSE is measured against the noiseless underlying function on held-out data.
Sparse RMSE is conditional on the learner accepting a model, so it must be
read together with the abstention and incorrect-support counts.

## Interpretation

1. The method recovered the exact support in 54–75 of 100 tasks per condition.
2. It abstained in 21–41 tasks rather than always forcing a mechanism choice.
3. It accepted an incorrect support in 1–7 tasks per condition.
4. Conditional on acceptance, sparse predictions had lower held-out RMSE than
   the dense least-squares baseline in these synthetic trials.
5. Prediction quality and mechanism identification are not the same thing:
   correlated features can yield similar predictions while obscuring which
   feature is causally or structurally responsible.

This is promising as a compact model-selection baseline, but the abstention
rate and residual false discoveries are substantial. It is not evidence of
general intelligence or transformer replacement.

## Limitations

- Gaussian synthetic noise only.
- One correlated distractor feature, not arbitrary covariance structures.
- Linear affine mechanisms only.
- Exhaustive support search up to three features; search cost grows
  combinatorially.
- BIC thresholds are configurable and change abstention/recovery tradeoffs.
- No measured wall-clock, memory bandwidth, or energy advantage is claimed.
