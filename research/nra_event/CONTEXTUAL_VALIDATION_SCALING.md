# Contextual Validation Sample-Size Stress Test

## Why this experiment exists

The 50-task contextual negative-control run accepted a false two-regime mean
mechanism on 39/50 heteroscedastic-noise tasks (78%). A separate independent
validation experiment still accepted 19/50 variance-only tasks (38%). The
current paired absolute-error gate therefore does not reliably distinguish a
conditional-mean change from a context-dependent noise scale.

## Protocol

For each synthetic task, fit the candidate contextual sparse-affine model and
the global sparse-affine baseline using the same 350 training observations.
Then evaluate the unchanged candidate on fresh, independent validation samples
of 250, 1,000, and 4,000 observations. The two task families are:

- A genuine two-regime conditional-mean switch.
- A single global conditional mean with context-dependent noise variance.

The primary negative-control metric is the false acceptance rate among
proposed candidates, with a Wilson 95% interval. Also report the paired
absolute-error gain and the mean lower confidence bound at each sample size.

## What would count as progress

A larger validation set should reduce false acceptance on the variance-only
control without destroying acceptance on genuine mean-switch tasks. If false
acceptance remains high, the issue is not merely sample size: the acceptance
statistic or model-selection objective needs to model heteroscedasticity
explicitly. No result is assumed in advance.

## Run

`python -m research.nra_event.benchmark_contextual_validation_scaling --tasks 25 --validation-sizes 250 1000 4000`

This is a synthetic statistical stress test, not a general mechanism learner,
energy benchmark, or transformer comparison.
