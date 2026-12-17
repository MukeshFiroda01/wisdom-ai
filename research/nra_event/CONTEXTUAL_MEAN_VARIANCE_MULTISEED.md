# Contextual Mean Discovery: Three-Seed Replication

## Status

The three-seed replication completed successfully on 2026-12-17 in research
workflow run #427, commit `b03309b3a291cc1719420f92727316baeea31f12`.
The full project workflow #709 also passed.

This report records the predeclared synthetic benchmark outputs. It does not
claim a general mechanism-discovery solution.

## Protocol

- Three independent seeds: 20261218, 20261219, 20261220.
- 12 tasks per family per seed (36 generated tasks per family).
- 500 training observations per task.
- 2,000 independently generated validation and test observations.
- Families: true conditional-mean switch, variance-only switch, and gradual
  conditional-mean transition.
- Compare the context-gated sparse-affine mean model against a global
  variance-weighted sparse-affine mean (WLS).
- Positive clean-test MAE gain means the contextual model's prediction is
  closer to the noiseless conditional mean than WLS.
- Each seed is reported separately; abstentions are not silently pooled.

## Primary result: clean conditional-mean recovery

| Family | Seed | Evaluated | Abstained | Contextual wins | Mean clean-MAE gain | Task-bootstrap 95% CI |
|---|---:|---:|---:|---:|---:|---:|
| True mean switch | 20261218 | 10/12 | 2 | 10/10 | +1.3205 | [1.2937, 1.3482] |
| True mean switch | 20261219 | 11/12 | 1 | 11/11 | +1.3212 | [1.2935, 1.3491] |
| True mean switch | 20261220 | 11/12 | 1 | 11/11 | +1.3270 | [1.2933, 1.3596] |
| Variance-only | 20261218 | 11/12 | 1 | 0/11 | -0.0265 | [-0.0348, -0.0201] |
| Variance-only | 20261219 | 12/12 | 0 | 0/12 | -0.0168 | [-0.0215, -0.0123] |
| Variance-only | 20261220 | 10/12 | 2 | 0/10 | -0.0196 | [-0.0271, -0.0133] |
| Gradual transition | 20261218 | 6/12 | 6 | 6/6 | +0.6449 | [0.5742, 0.7168] |
| Gradual transition | 20261219 | 6/12 | 6 | 6/6 | +0.6406 | [0.6039, 0.6836] |
| Gradual transition | 20261220 | 8/12 | 4 | 8/8 | +0.6482 | [0.6128, 0.6897] |

Across the three seeds:
- True mean switch: 32 accepted/evaluated tasks; contextual clean-MAE gain
  was positive on all 32. Four of 36 tasks abstained.
- Variance-only: 33 evaluated tasks; contextual clean-MAE gain was negative
  on all 33. Three of 36 tasks abstained.
- Gradual transition: 20 evaluated tasks; contextual clean-MAE gain was
  positive on all 20, but 16 of 36 tasks abstained.

These are conditional-on-acceptance task results. They are not 36/36
unconditional accuracy claims, and task-bootstrap intervals do not quantify
uncertainty over all possible data-generating systems.

## Secondary predictive-score caution

The contextual-vs-WLS validation and noisy-test Gaussian log-score differences
were not uniformly positive across seeds, even where clean conditional-mean
recovery was consistently better. In particular, the true-switch noisy-test
log-score gains varied substantially across seeds. Thus the clean-function
recovery result must not be presented as a universal improvement in observed
noisy prediction or calibrated likelihood.

The benchmark assumes a Gaussian observation model and uses a particular
training-only variance split to construct WLS. It is a useful explicit
heteroscedastic baseline, not an exhaustive best-possible estimator.

## Interpretation

The replication supports a narrow claim:

> In these synthetic five-dimensional sparse-affine tasks, the contextual
> learner recovered the noiseless conditional mean better than the specified
> WLS global-mean baseline on every accepted true-switch task, while it did
> not improve clean mean recovery on accepted variance-only tasks.

The gradual-transition results show that a two-regime approximation can also
help approximate a smooth transition on accepted tasks. That is not evidence
that the true mechanism is discrete; high abstention is important here.

The earlier contextual validation gate remains unsafe as a general discovery
test: its paired absolute-error criterion accepted variance-only controls,
and its false acceptance increased with validation sample size. This
replication does not erase that negative result. It shows that clean-target
diagnostics and an explicit heteroscedastic WLS comparator expose a useful
difference in this controlled family.

## Next falsification tests

1. Increase task count and use additional independent seed ranges.
2. Vary noise ratios, signal separation, threshold imbalance, correlated
   context variables, and irrelevant high-dimensional features.
3. Add heavy-tailed and non-Gaussian noise, variance changes in both directions,
   and variance changes on a feature different from the mean-switch feature.
4. Compare against correctly specified heteroscedastic regression, robust
   regression, change-point methods, and small neural conditional-mean models.
5. Report acceptance/abstention, clean mean error, noisy predictive score,
   calibration, runtime, and peak RSS separately.
6. Keep the contextual learner research-only until false-discovery control
   holds under these harder controls.

## Scope boundary

All tasks are synthetic and low-dimensional. The experiment does not measure
hardware energy, end-to-end system latency, real-world sensor performance,
language reasoning, or comparison with transformer models. It does not show
that transformers or matrix multiplication are obsolete.
