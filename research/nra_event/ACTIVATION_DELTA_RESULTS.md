# Sparse activation delta benchmark results

## Validation

The isolated NRA workflow completed successfully on the PR merge ref containing
the sparse-delta implementation and its corrected transition test:

- 33 research tests passed.
- All benchmark cases reported exact output equivalence against full recomputation.
- The sparse-delta benchmark ran at 256, 1,024, and 4,096 nodes; degree 4 and
  16; initial active fractions 1% and 25%; and changed-source fractions 1%,
  10%, and 50%.

The later branch-head change only adjusts the existing concurrent shadow
adapter test. The full WISDOM workflow for the earlier push was cancelled
before its test step completed, so this result does not claim a full-suite pass.

## Representative 4,096-node results

Median milliseconds; graph construction is excluded.

| Degree | Initially active | Changed sources | Sparse delta | Full output update | Full recompute |
|---:|---:|---:|---:|---:|---:|
| 4 | 1% | 1% (41) | 0.0601 | 0.0644 | 0.2276 |
| 4 | 1% | 10% (410) | 0.5482 | 0.5736 | 0.4005 |
| 4 | 1% | 50% (2,048) | 2.4823 | 2.4721 | 1.1067 |
| 4 | 25% | 1% (41) | 0.0663 | 0.0754 | 0.6539 |
| 4 | 25% | 10% (410) | 0.5863 | 0.5960 | 0.8261 |
| 4 | 25% | 50% (2,048) | 2.4612 | 2.5042 | 1.4363 |
| 16 | 1% | 1% (41) | 0.1819 | 0.1850 | 0.3051 |
| 16 | 1% | 10% (410) | 1.5221 | 1.4523 | 0.8270 |
| 16 | 1% | 50% (2,048) | 6.0158 | 6.3003 | 3.0132 |
| 16 | 25% | 1% (41) | 0.1641 | 0.1849 | 1.5689 |
| 16 | 25% | 10% (410) | 1.3581 | 1.3522 | 1.9803 |
| 16 | 25% | 50% (2,048) | 5.8806 | 6.0296 | 3.8427 |

## Interpretation

1. The delta API is correct for the tested cases: applying its returned
   threshold transitions to the previous output vector exactly reconstructs
   the full recomputation result.
2. It is useful when only a small fraction of source nodes changes. At 4,096
   nodes and 1% changed sources, it beats this Python full-recompute baseline
   in all four degree/initial-activity combinations shown.
3. At 10% changed sources the result is mixed. At 50%, incremental updates
   lose to full recomputation in every shown case.
4. Returning sparse output deltas is only marginally faster than the same
   incremental update while materializing a full output vector. The main
   benefit is reduced output communication/storage for consumers that already
   retain prior state, not a major reduction in internal update work.
5. These are synthetic Python timings on a shared CI runner. They exclude
   construction, do not measure RSS or energy, and compare against a Python
   recomputation baseline—not optimized NumPy/BLAS or SciPy sparse kernels.

## Decision

Keep the primitive as a conditional optimization for low-change workloads.
Do not claim it is a general NRA speedup or evidence of model-level efficiency.

## Next experiment

Benchmark the same incremental update workload against optimized dense NumPy
and SciPy CSR implementations on identical graphs. Include graph construction,
steady-state RSS, update throughput, output materialization, and exact
equivalence. Sweep change rates densely around the crossover region (1%, 2%,
5%, 10%, 20%, 50%, 100%). If the Python incremental method cannot beat the
optimized baselines, test a compiled/native event kernel before adding more
architecture complexity.
