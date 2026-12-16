# Noisy Sparse Mechanism Identification

## Question

Can a sparse affine mechanism still be recovered when observations contain noise
and some input coordinates are strongly correlated?

## Method

The exact learner remains a separate noiseless baseline. This experiment adds
a conventional statistical method:

- Enumerate feature supports up to a configured maximum size.
- Fit each support with least squares.
- Score fits using Bayesian Information Criterion (BIC).
- Abstain if a distinct support is within a configurable BIC margin of the best.
- Evaluate support recovery and held-out prediction error.

This is not a new optimizer or learning theory. It is a controlled test of
identifiability and compact mechanism recovery under measurement noise.

## Benchmark design

The benchmark uses synthetic 8-dimensional inputs and a known target:

`y = 1.5 + 2.0 x_1 - 0.7 x_4 + \epsilon`

A distractor feature is correlated with `x_1` at levels 0, 0.9, and 0.99.
Noise standard deviations are 0.01, 0.05, 0.2, and 0.5. Each task uses
240 training and 100 held-out examples. The dense baseline fits all input
coordinates using least squares.

Reported metrics:
- Exact support recovery count.
- Abstention count.
- Held-out RMSE when the sparse model is accepted.
- Dense baseline held-out RMSE.

## Early local simulation

A 12-task-per-condition simulation produced the following observations:

- BIC sometimes abstained even when the data-generating mechanism was sparse.
- Strong correlation did not always force failure, but support recovery varied
  across noise levels and random samples.
- When a sparse model was accepted, held-out RMSE was generally lower than the
  dense baseline in this synthetic setting.
- This is not yet a robust statistical conclusion: only 12 tasks per condition
  were used in this early simulation.

The benchmark committed to the repository is the reproducible source of truth;
CI results must be checked before treating its output as validated.

## Limitations

- Gaussian synthetic noise only.
- One correlated distractor feature, not arbitrary covariance structures.
- Linear affine mechanisms only.
- Exhaustive support search up to three features; search cost grows combinatorially.
- BIC thresholds are configurable and can change abstention/recovery tradeoffs.
- No measured wall-clock, memory bandwidth, or energy advantage is claimed.
- This experiment does not demonstrate transformer replacement or general
  intelligence.
