# Residual Drift Detection: Benchmark Results

**Status:** completed synthetic benchmark; exploratory evidence only  
**Code revision:** `5538104863e19051da8bfc2deba7eb6677f87e1c`  
**Workflow run:** `50220266374`  
**Artifact:** `residual-drift-detection` (GitHub Actions artifact)  
**Seeds:** 101–130 (30 seeds), 30 tasks per seed and condition (900 tasks per condition)  
**Training examples:** 180 per task; Gaussian observation noise SD 0.2  
**Calibration sizes:** 10, 20, 50, 100  
**Empirical reference:** 200 independent in-distribution reference blocks per task and calibration size

## Question

Can a labelled post-training residual batch detect a large target-mechanism change while keeping false alarms reasonably controlled on stable data and an irrelevant-feature covariate shift?

This is conventional residual monitoring used as a control in the NRA research programme. It is not an NRA-specific algorithm.

## Results

False-alarm rate on the two no-target-drift conditions (stable and irrelevant-feature covariate shift):

| Calibration examples | Gaussian variance approximation | Empirical 95th-percentile threshold |
|---:|---:|---:|
| 10 | 8.22% | 5.11% |
| 20 | 7.00% | 4.00% |
| 50 | 8.89% | 6.11% |
| 100 | 7.56% | 5.11% |

The empirical detector's observed false-alarm rates are near its nominal 5% target, though the finite-sample rates vary with calibration size. At 900 tasks, the empirical stable-condition Wilson 95% intervals were:
- n=10: 3.85%–6.75%
- n=20: 2.90%–5.49%
- n=50: 4.72%–7.87%
- n=100: 3.85%–6.75%

On the deliberately large target-mechanism change, both detectors alarmed on **900/900 tasks (100% observed detection)** at every calibration size. The Wilson 95% interval for 900/900 is 99.57%–100%.

The stable and irrelevant-feature-shift results match exactly because the shifted feature is deliberately irrelevant to the target equation. This is a negative control: the model's true input-output relationship remains valid despite the changed marginal relationship of that distractor feature.

## Interpretation

1. The independent empirical threshold is better calibrated than the Gaussian variance approximation in this particular synthetic setup.
2. The benchmark supports detection of a large residual-distribution change, not subtle or gradual mechanism drift.
3. Residual alarms indicate degraded predictive fit; they do not identify the cause. Noise increases, label-quality changes, omitted variables, and mechanism changes can all raise residuals.
4. No adaptation or repair is performed after an alarm.
5. Calibration and monitoring use labelled examples. This is not zero-shot or unsupervised drift detection.

## Limitations and next experiments

- Synthetic linear mechanisms only; no real-world datasets or external reproduction.
- Only one irrelevant-feature shift control; add causal-feature covariate shifts and other distribution shifts.
- Sweep predeclared small, medium, and large target-drift magnitudes to estimate detection power, not just one easy 100%-detection case.
- Add increased-noise and outcome-noise controls to test whether alarms can distinguish predictive degradation from mechanism changes (they should not be interpreted as causal diagnoses).
- Report detection delay and repeated-monitoring false-alarm accumulation for sequential use.
- Evaluate adaptation separately against a frozen model and ordinary refitting, including adaptation cost and post-adaptation test error.
- Include end-to-end runtime and memory if making efficiency claims.

**Conclusion:** the empirical residual threshold is a useful conventional baseline for detecting a large synthetic predictive shift with approximately nominal false alarms in the tested controls. This does not establish general drift diagnosis, adaptation, or NRA architectural superiority.
