# Held-Out Validation for Context-Gated Mechanism Discovery

## Motivation

The original context-gated sparse-affine benchmark selected a threshold and
judged the candidate using the same training sample. A variance-only change
was accepted as a two-mechanism explanation in the small negative-control
pilot. That is a real false-positive mode.

## Protocol

Each synthetic task is split before model fitting:

- 350 training examples: fit the global baseline and discover the candidate
  context feature, threshold, and local sparse-affine maps.
- 250 independent validation examples: accept the candidate only if the
  one-sided 95% normal lower confidence bound for paired absolute-error
  improvement over the global baseline is positive.
- 400 untouched test examples: evaluate prediction error only after validation
  accepts the candidate.

Two families are compared: a true two-regime mean switch, and a single global
mean mechanism with context-dependent noise variance. The latter is a negative
control: variance changes alone must not be reported as a change in the
conditional mean mechanism.

## Interpretation

Validation is a guard against reusing the discovery sample, not a formal
guarantee. The interval is approximate, task counts are finite, and the
synthetic family is narrow. Report Wilson intervals for task-level acceptance.
Increase task counts and add nonlinear, gradual-switch, and latent-context
controls before claiming reliable false-discovery control.

Run:

`python -m research.nra_event.benchmark_contextual_validation --tasks 20`

This experiment measures predictive mechanism selection, not energy,
hardware efficiency, or general intelligence.
