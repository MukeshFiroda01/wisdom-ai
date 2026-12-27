# G4 shared estimator cross-domain implementation

This branch replaces three domain-local OLS implementations with one unchanged estimator primitive: `fit_linear_with_intercept`.

## Domains using the same primitive

1. Static intervention-supported mechanism transfer: feature matrix -> outcome.
2. Temporal system identification: state/control matrix -> next state.
3. Dispatch policy learning: one-dimensional job-size matrix -> per-arm expected service cost. The domain adapter selects arm rows; both arm fits use the same solver.

The domain-specific data generators, intervention assignment processes, task objectives and held-out evaluation metrics remain separate. Only the fitting primitive is shared. The common function has no domain flags, branch-specific hyperparameters, or per-domain estimator choices.

## Verification plan

The added contract test spies on all three adapters and verifies that all four underlying fits (one static, one temporal, two dispatch arms) call the exact same function. A dedicated workflow reruns each 30-seed benchmark with the same declared sample-size regimes and retains separate JSON artifacts.

## Scientific caution

This is a stronger implementation-level test of one unchanged estimator across three distinct synthetic application domains. It is not evidence of real-world transfer, causal graph discovery, or broad out-of-distribution generalization. G4 should only be marked passed if the common-core workflow succeeds, all three raw artifacts are inspected, and the gate's three-domain criterion is judged to be met under the frozen protocol.
