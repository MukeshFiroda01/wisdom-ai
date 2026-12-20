# Intervention-supported mechanism transfer

## Research question

Can intervention data help NRA distinguish a stable mechanism from a
non-causal observational proxy, then transfer the mechanism to an interventional
test environment?

## Controlled synthetic system

A hidden variable (U) causes two observed proxies, (X_0) and (X_2):

- Observationally, (X_0=U+epsilon_0).
- (X_2=3U+epsilon_2) in both regimes.
- The target is (Y=2U+epsilon_Y).
- On intervention rows, (X_0) is independently randomized while (U),
  (X_2), and (Y) retain their structural mechanisms.

Thus (X_0) is correlated with the target observationally but is not a cause
of it. (X_2) remains a proxy for the hidden cause under intervention.

## Comparison

The baseline fits ordinary least squares using observational rows only.
The intervention-supported model uses the same estimator and feature set but
also receives randomized-(X_0) rows. Evaluation uses a separately seeded
interventional environment.

Metrics include interventional test RMSE and fitted coefficients, especially
the coefficient assigned to the non-causal proxy (X_0).

## Falsification and limitations

This is a controlled hidden-confounder mechanism-transfer experiment, not
causal graph discovery. The generator and intervention semantics are known.
It does not establish that NRA can infer unknown causal graphs, identify
arbitrary confounding, or reason counterfactually in open environments.

Follow-up work should vary confounder strength, intervention coverage, sample
size, noise, nonlinear mechanisms, hidden-confounder count and mechanism
changes. Compare invariant causal prediction, intervention-based causal
discovery, and non-causal predictive baselines. Report multiple seeds and
confidence intervals before making any general claim.

## Reproduction

```bash
python -m pytest -q tests/research/test_nra_event_causal_intervention.py
python -m research.nra_event.benchmark_causal_intervention
```
