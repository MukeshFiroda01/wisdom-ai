# Profile-calibrated activation backend planner — results

## Validation

GitHub Actions run 222 completed successfully on commit `dc60d4303bac0cdbb2fa43ba33b50bcedb3f3e46`.

- All isolated NRA research tests passed.
- All benchmark stages completed, including the execution planner.
- The planner benchmark compared 32 calibration cases (256- and 1,024-node graphs) with 16 held-out 4,096-node cases.
- Every evaluated backend case reported exact output equivalence.

## Held-out result

| Metric | Result |
|---|---:|
| Calibration cases | 32 |
| Held-out cases | 16 |
| Mean regret vs per-case fastest backend | 1.1419× |
| Median regret | 1.0000× |
| Worst regret | 2.7023× |
| Backend selections | SciPy CSR: 14; Numba native full output: 2 |

Regret is selected-backend latency divided by the fastest backend's measured latency for that exact held-out case. A value of 1.0 means the selector matched the measured winner.

The median was optimal, but the worst case was not: at 4,096 nodes, degree 4, 1% active and 1% changed, the selector chose SciPy CSR (0.0354 ms) while Numba native full output measured 0.0131 ms, a 2.70× regret. Another sparse case also favored Numba. The planner therefore has a real but imperfect ability to select across backend families; it is not yet reliable enough for production routing.

## Interpretation

1. **The selector usually chose the right backend family.** SciPy CSR won 14 of 16 held-out cases; Numba native full output won the remaining two.
2. **The current log-linear model missed a narrow low-activity/low-change regime.** Its worst miss was substantial even though the median regret was zero.
3. **The benchmark does not show that learning a planner beats a fixed backend.** SciPy CSR was selected in 14/16 cases and is the obvious strong fixed baseline to compare in the next evaluation.
4. **Exact output parity held** across all measured cases; this is a latency-selection experiment, not a quality trade-off.

## Limitations

- Synthetic fixed-topology activation graphs only.
- Training and test use the same graph generator family; only graph size is held out.
- Build, compilation, warm-up and backend switching costs are excluded.
- Memory constraints use estimated numeric payload, not process RSS.
- No energy, concurrency, tail-latency or end-to-end WISDOM workload is measured.
- Three timing repeats on shared CI hardware are not a stable cross-machine latency model.

## Decision and next experiment

Keep the planner research-only. Do not integrate it into WISDOM's production answering path.

Next, compare the learned selector against:
- always-SciPy-CSR;
- always-Numba-native-full-output;
- the per-case oracle (an unattainable upper bound).

Then expand the held-out matrix across graph sizes and workload families, add backend build/switching costs and process RSS, and measure on more than one hardware class. A selector is useful only if it beats a simple fixed policy after those costs.
