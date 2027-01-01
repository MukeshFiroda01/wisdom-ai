# G4 shared-core three-domain results — 2026-12-27

## Frozen method and implementation

All three domain adapters now call the exact same function:
`research.nra_event.g4_shared_estimator.fit_linear_with_intercept`.

The shared implementation constructs a float64 design matrix with an intercept, validates finite/shape/sample conditions, and calls NumPy `lstsq(..., rcond=None)`. The static and temporal domains fit one outcome model each; the dispatch adapter calls the same core independently for each of its two server arms. Domain-specific feature construction and intervention assignment remain outside the solver.

Contract test `test_all_three_domain_adapters_delegate_to_the_same_solver` spies on all three adapters and confirms all four model fits use that exact shared function.

## Workflow verification

- Shared-core workflow: [52121382119](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52121382119) — contract tests and all three 30-seed confirmatory reruns succeeded.
- Temporal domain regression and multiseed audit: [52121381865](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52121381865) — success.
- Dispatch domain regression and multiseed audit: [52121381837](https://github.com/MukeshFiroda01/wisdom-ai/actions/runs/52121381837) — success.
- PR #65 remains open and unmerged.

Combined artifact: `nra-g4-shared-core-three-domain`, ID `17980991231`.
ZIP SHA-256: `b4b03aede019098d5de78e7d5cfafbcb0bf85db3804395656a1abe9ad74aba75`.

Contained JSON SHA-256:
- Static intervention: `fcdb40b92c3e307922846d0bcbe7c1756b6d9c66fe03a2a42a98af2886eef98f`.
- Temporal dynamics: `40c90cf928a86a87b53a121482d2fadc4b50bedc6f218ce47a45e3f98521c642`.
- Dispatch policy: `e1efe7a49b89c3e70c45db4939d677beab39344141d6df243b5679bd76c02173`.

## Results

All domains use 30 independent seeds and seed-level 95% bootstrap intervals.

### 1. Static hidden-confounder intervention

Twelve declared cells (four confounder strengths × three intervention sample sizes) all had positive relative RMSE reduction and strictly positive 95% lower bounds.

| Confounder strength | Intervention n | Mean relative RMSE reduction | 95% CI |
|---:|---:|---:|---:|
| 0.5 | 250 | 43.03% | 42.35–43.69% |
| 0.5 | 1,000 | 61.19% | 60.85–61.55% |
| 0.5 | 4,000 | 65.38% | 65.10–65.66% |
| 1.0 | 250 | 66.55% | 66.05–67.01% |
| 1.0 | 1,000 | 75.88% | 75.65–76.11% |
| 1.0 | 4,000 | 77.04% | 76.83–77.24% |
| 3.0 | 250 | 76.28% | 75.88–76.67% |
| 3.0 | 1,000 | 77.73% | 77.34–78.09% |
| 3.0 | 4,000 | 77.84% | 77.45–78.20% |
| 8.0 | 250 | 38.76% | 35.56–41.90% |
| 8.0 | 1,000 | 39.14% | 35.97–42.33% |
| 8.0 | 4,000 | 39.20% | 35.98–42.36% |

### 2. Temporal system identification

Sample-matched observational versus randomized-control OLS, 30 seeds:

| Intervention n | Mean relative RMSE reduction | 95% CI |
|---:|---:|---:|
| 250 | 43.49% | 43.12–43.85% |
| 1,000 | 43.61% | 43.25–43.95% |
| 4,000 | 43.64% | 43.29–43.98% |

### 3. Dispatch policy learning

Held-out expected-regret reduction, 30 seeds:

| Intervention n | Mean relative regret reduction | 95% CI | Positive seeds |
|---:|---:|---:|---:|
| 250 | 90.56% | 85.88–94.61% | 30/30 |
| 1,000 | 98.53% | 97.74–99.23% | 30/30 |
| 4,000 | 99.45% | 99.00–99.74% | 30/30 |

## G4 decision and scope

**G4 is now supported as a bounded pass across three independently specified synthetic intervention domains using one unchanged estimator implementation.** The shared-core contract test passed, and all three 30-seed benchmark suites passed with positive improvements and positive lower confidence bounds in every declared condition.

This is not a claim of real-world transfer, general causal discovery, or transfer to unrelated learning paradigms. All domains are synthetic and share a linear least-squares estimator; therefore this result is specifically an implementation-level and task-domain transfer result for intervention-supported linear mechanism estimation. A broader claim would require external datasets and/or non-linear, non-OLS domains.

No other gate status changes by this report.
