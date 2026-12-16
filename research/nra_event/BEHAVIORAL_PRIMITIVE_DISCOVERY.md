# Behavior-first primitive discovery

## Question

Can the system infer a reusable computation from demonstrations without being given a symbolic operator name or a pre-written implementation?

## First hypothesis family

The initial experiment searches only the exact elementwise affine family f(x) = a*x + b. It estimates rational parameters from paired input/output values, requires at least two distinct inputs, and rejects a candidate if any observed pair contradicts it. The resulting primitive can be applied to unseen integer sequences.

This is intentionally a narrow, falsifiable first step. It is not general operator induction, and affine fitting is a classical, low-complexity problem.

## What is and is not learned

- Input: demonstrations containing numeric values and their outputs.
- Hidden from the learner: the operator's name and its parameter values.
- Learned: exact rational slope and intercept.
- Not learned: branching, state, sequence reordering, variable-length output, nonlinear functions, or compositions of multiple unknown operators.
- Verification: demonstrations are checked exactly; held-out inputs must be tested separately to measure extrapolation.

## Required comparisons

1. Fixed NRA toy DSL without the inferred primitive.
2. Same DSL plus the inferred primitive.
3. A hand-coded affine baseline with parameters supplied.
4. A parameter-fitting baseline using the same demonstrations.

The fourth comparison matters: success here may simply reproduce ordinary linear regression / exact interpolation. Any claim of architectural advantage must beat that baseline on a broader task family.

## Falsification and next expansion

The experiment is not useful if it only recovers affine maps. Extend the hypothesis space one family at a time (piecewise affine, permutation, aggregation, finite-state transducer), use held-out counterexamples, and charge for model-description length and search cost. Reject the approach if its generalization, total compute, or memory is worse than simple fitting and standard program synthesis.

No runtime, energy, transformer-replacement, or intelligence claim follows from this experiment.

## Second hypothesis family: one-threshold piecewise affine

The next extension infers two exact affine regimes separated by one unknown input threshold. It requires at least three distinct observations in each regime, rejects globally affine data as unnecessarily complex, and selects a balanced split deterministically. This lets the learner discover a simple conditional rule from demonstrations without being told the switch point or either affine formula.

The benchmark generates independent piecewise-affine tasks and evaluates predictions outside the training range. This is still a constrained function-fitting experiment, not general program induction. In particular, a one-threshold piecewise model can fit some finite datasets that do not follow that rule outside the observed range; held-out testing and counterexamples remain essential.
