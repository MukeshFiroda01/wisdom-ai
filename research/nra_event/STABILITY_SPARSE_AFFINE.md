# Bootstrap Stability for Sparse Mechanism Discovery

## Research question

Does a sparse support selected by BIC remain selected when the training
observations are resampled? A model that predicts well but changes its chosen
features under small data perturbations should not be treated as a reliable
mechanism explanation.

## Method

The prototype first fits the existing BIC sparse-affine learner on all data.
It then resamples rows with replacement, repeats the same BIC selection, and
measures how often the full-data support reappears. It returns the full-data
model only when every output's support frequency reaches a configurable
threshold (default 0.8). Otherwise it abstains.

This is a stability diagnostic around a conventional estimator, not a new
learning algorithm. Bootstrap frequency is not a posterior probability and
does not establish causality.

## Benchmark

The benchmark compares plain BIC acceptance with the stability-filtered
acceptance over synthetic sparse affine systems. It varies one distractor's
correlation with an active feature and measurement noise. It reports correct
support recoveries, abstentions, and selected-support frequencies.

Run locally:

`python -m research.nra_event.benchmark_stability_sparse_affine --tasks 20 --bootstraps 20`

## Interpretation rules

- Higher correct-support count is useful only alongside abstention count.
- A drop in incorrect accepted supports may justify abstention, not a claim of
  better prediction.
- If high correlation causes both methods to choose interchangeable features,
  the support may be statistically non-identifiable from the observations.
- Bootstrap repetitions add computation. This method is a diagnostic, not an
  inference-time optimization.

## Limitations

Synthetic Gaussian-noise linear systems only; one correlated distractor;
finite bootstrap repetitions; fixed BIC learner and support-size cap. Results
must not be generalized to nonlinear, sequential, causal, or language tasks.
