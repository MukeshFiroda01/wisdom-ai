# WISDOM Research Lab — prototype 0.1

Seven independent, CPU-first research workbenches. This package is deliberately separate from WISDOM's production assistant and NRA-X telemetry shadow. It uses only the Python standard library at runtime; tests use pytest.

## First executable instrument in each division

| Division | Prototype | What it can establish now | What it cannot establish |
|---|---|---|---|
| NRA / computation | Exact affine primitive discovery from demonstrations | Whether a tiny learner recovers a rule and predicts held-out inputs | General algorithm discovery or superiority over conventional synthesis |
| Materials | Uncertainty-aware candidate triage | Transparent ranking from supplied normalized estimates | Real material properties, synthesis feasibility, lifecycle impact |
| Energy | Cycle energy accounting | Conservation, losses, round-trip efficiency from measured/specified inputs | Device performance or novel storage chemistry |
| Particle/state science | Finite 1-D Ising ring | Exact energy/order parameter for a small model | New phases or predictions for real materials |
| Scientific discovery | Dimensional consistency checks | Rejects dimensionally inconsistent equations | Proof that a dimensionally valid equation is true |
| Protection | Exponential narrow-beam attenuation | Transmission under a narrowly stated ideal model | Complete shielding design; buildup, spectra, geometry and secondary effects |
| Planetary resilience | Dependency-graph service retention | Fraction of critical services reachable after node failures | Real infrastructure risk without validated dependency and recovery data |

## Run

From the repository root:

```bash
python -m pytest tests/test_research_lab.py -q
```

No network, GPU, API key, or paid service is required. To import locally, run Python with the repository root on `PYTHONPATH`.

## Research integrity rules

1. Every experiment must record hypothesis, method, assumptions, inputs, outputs, limitations, and provenance.
2. Keep synthetic demonstrations separate from measured observations.
3. Freeze train/validation/test partitions before tuning; do not reuse held-out data for model selection.
4. Compare against simple and strong conventional baselines, including total discovery, setup, inference, and maintenance cost.
5. Report uncertainty and failed replications; no prototype or CI pass counts as a scientific gate passing.
6. Keep each division independently falsifiable. Shared infrastructure must not force shared scientific assumptions.

## Status

This is an initial instrument scaffold, not a validated research result. The prototypes intentionally cover narrow, auditable cases first. Each division needs literature-grounded datasets, domain-specific models, baseline suites, uncertainty calibration, and independent reproduction before making scientific claims.
