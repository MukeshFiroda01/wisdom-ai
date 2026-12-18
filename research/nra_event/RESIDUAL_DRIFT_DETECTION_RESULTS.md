# Residual Drift Detection: Expanded Benchmark Results

**Status:** completed synthetic benchmark; exploratory evidence only  
**Code revision:** `515e23f93c11335ef4e9e0fcbe06f9b886d60667`  
**Workflow run:** `50251512062`  
**Artifact:** `residual-drift-detection` (GitHub Actions artifact `17207235449`)  
**Seeds:** 101–130 (30 seeds), 30 tasks per seed and condition (900 tasks per condition and calibration size)  
**Training examples:** 180 per task; Gaussian observation noise SD 0.2  
**Calibration sizes:** 10, 20, 50, 100  
**Empirical reference:** 200 independent in-distribution reference blocks per task and calibration size

## Question

How does labelled post-training residual monitoring respond to weak-to-large target-mechanism changes, while keeping alarms controlled under stable data and an irrelevant-feature covariate shift? Does it also alarm when outcome noise increases without changing the conditional-mean mechanism?

This is conventional residual monitoring used as a control in the NRA research programme. It is not an NRA-specific algorithm.

## Conditions

- Stable: unchanged input distribution and target mechanism.
- Covariate shift only: a deliberately irrelevant feature changes its marginal correlation; the target equation remains unchanged.
- Outcome-noise increase: outcome-noise standard deviation is tripled; the conditional-mean mechanism remains unchanged.
- Mechanism drift: the target mean is interpolated from the training mechanism toward a distinct target mechanism at strengths 0.10, 0.25, 0.50, and 1.00.

Two detectors are compared: a Gaussian residual-variance approximation and an independent empirical 95th-percentile threshold based on reference blocks.

## Results

Each cell is alarms / 900 tasks (observed alarm rate).

### Stable and irrelevant-feature covariate-shift controls

The stable and covariate-shift-only rows are identical by construction: the shifted feature is irrelevant to the target equation. They are not two independent replications.

| Calibration examples | Gaussian: stable | Empirical: stable |
|---:|---:|---:|
| 10 | 74/900 (8.2%) | 46/900 (5.1%) |
| 20 | 63/900 (7.0%) | 36/900 (4.0%) |
| 50 | 80/900 (8.9%) | 55/900 (6.1%) |
| 100 | 68/900 (7.6%) | 46/900 (5.1%) |

The empirical detector is closer to its nominal 5% target in these runs, although finite-sample variation remains. The Gaussian approximation is consistently more alarm-prone in the stable condition.

### Target-mechanism drift detection

| Calibration examples | Drift strength 0.10: Gaussian | Drift strength 0.10: empirical | Strength 0.25 | Strength 0.50 | Strength 1.00 |
|---:|---:|---:|---:|---:|---:|
| 10 | 661/900 (73.4%) | 635/900 (70.6%) | 100.0% / 99.9% | 100.0% / 100.0% | 100.0% / 100.0% |
| 20 | 812/900 (90.2%) | 808/900 (89.8%) | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |
| 50 | 894/900 (99.3%) | 896/900 (99.6%) | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |
| 100 | 899/900 (99.9%) | 900/900 (100.0%) | 100.0% / 100.0% | 100.0% / 100.0% | 100.0% / 100.0% |

For columns with two percentages, the first is Gaussian and the second empirical. At 900/900 detections, the Wilson 95% interval is 99.57%–100%. The weak-drift result is the informative sensitivity result: detection improves materially as labelled calibration size increases.

### Increased outcome noise (no mechanism change)

| Calibration examples | Gaussian alarms | Empirical alarms |
|---:|---:|---:|
| 10 | 897/900 (99.7%) | 895/900 (99.4%) |
| 20 | 900/900 (100.0%) | 900/900 (100.0%) |
| 50 | 900/900 (100.0%) | 900/900 (100.0%) |
| 100 | 900/900 (100.0%) | 900/900 (100.0%) |

These are false alarms if the task is specifically to diagnose a changed conditional-mean mechanism. They are valid warnings of degraded predictive residuals. This distinction is central: residual monitoring detects predictive degradation, not its cause.

## Interpretation

1. The independent empirical threshold has better stable-condition alarm calibration than the Gaussian approximation in this synthetic setup.
2. With 10 labelled calibration examples, weak drift detection is only about 71–73%; at 50 examples it is about 99.3–99.6%. Calibration volume materially affects sensitivity.
3. Moderate and larger changes are easy to detect in this generator; that should not be mistaken for broad generalization.
4. Both detectors alarm almost universally when outcome noise triples, despite no change in the conditional-mean mechanism. Neither can distinguish noise inflation from mechanism change.
5. The irrelevant-feature shift is intentionally harmless to the target relationship. It does not test shifts in causal/target-relevant features.
6. No adaptation or repair is performed after an alarm. Calibration and monitoring use labelled examples.

## Limitations and next experiments

- Synthetic linear mechanisms only; no real-world datasets or external reproduction.
- The weak-drift strengths are generator interpolation parameters, not standardized effect sizes; quantify them relative to baseline residual variance before comparing across datasets.
- The irrelevant-feature covariate-shift control leaves the target relationship untouched; add target-relevant covariate shifts and support/overlap violations.
- Add repeated sequential monitoring and measure cumulative false alarms, detection delay, and monitoring overhead.
- Evaluate adaptation separately against a frozen model and ordinary refitting, including adaptation cost and post-adaptation test error.
- Report runtime, memory, and total reference-calibration cost before making efficiency claims.
- The stable and irrelevant-feature conditions are identical by construction, so they must not be counted as independent evidence.

**Conclusion:** In this synthetic benchmark, labelled residual monitoring detects weak mechanism changes more reliably with larger calibration batches, and the empirical reference threshold is better calibrated on the tested stable controls. However, the same detectors also alarm under increased outcome noise and cannot identify drift cause. This is evidence about a conventional monitoring baseline, not proof of general drift diagnosis, adaptation, or NRA architectural superiority.
