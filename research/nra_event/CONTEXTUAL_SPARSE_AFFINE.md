# Context-Gated Sparse Affine Discovery

## Question

Can a learner discover that the same input space contains two different sparse
mechanisms, with an observed context coordinate selecting which mechanism is
active?

## Method

The prototype searches one axis-aligned context threshold. It fits a sparse
affine map independently on either side using the existing least-squares + BIC
learner. It compares the two-regime score against a single global sparse model
and abstains unless the two-regime fit improves BIC by a minimum margin. Near
equivalent distinct partitions also cause abstention.

This is a bounded hybrid-systems identification baseline. It does not invent
an unrestricted gating architecture: one threshold, two regimes, affine local
rules, and an observed context feature are assumed.

## Benchmark

Synthetic five-dimensional systems use context feature 0 and two distinct
two-feature affine rules. The benchmark varies Gaussian noise and reports
acceptance, correct gate identification, correct local supports, and held-out
prediction error against the noiseless target. A single global sparse affine
fit is included as a baseline.

Run:

`python -m research.nra_event.benchmark_contextual_sparse_affine --tasks 30`

## Important distinction

A successful result would show that context-dependent sparse mechanisms can
be recovered in this controlled family. It would not show that the learner can
discover arbitrary nonlinear regimes, infer latent context, or replace
transformers. The next harder tests are noisy nonlinear switching, multiple
context variables, gradual transitions, temporal regime changes, and
out-of-distribution contexts.

## Limitations

- Exactly two regimes and one scalar threshold.
- Context coordinate is observed.
- Local maps are affine and limited to a configured support size.
- Gaussian noise and synthetic inputs.
- Exhaustive support search is combinatorial.
- No compute/energy advantage is claimed without direct end-to-end measurement.
