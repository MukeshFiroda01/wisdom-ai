# Incremental activation versus optimized backends — results

## Validation

GitHub Actions run 86 completed successfully for commit `a2799fc`.

- The isolated NRA test stage passed.
- The concept, kernel, incremental-update, and sparse-delta benchmark stages passed.
- The new activation-backend benchmark completed.
- Every activation-backend case reported exact output equivalence across the incremental implementation, NumPy dense matvec, and SciPy CSR matvec.

The dedicated test file `tests/research/test_nra_event_activation_backends.py` was added after that run's workflow test list had already been checked out. The workflow was then updated in commit `0ecd06f` to include it. That latest workflow change still needs its own CI result; do not treat the earlier run as validation of that dedicated test.

## Representative results: 4,096 nodes, 25% initially active

Median update time in milliseconds; graph construction is reported separately. Degree 4 means 16,384 edges; degree 16 means 65,536 edges.

| Degree | Changed sources | NRA incremental | NRA sparse delta | NumPy dense BLAS | SciPy CSR |
|---:|---:|---:|---:|---:|---:|
| 4 | 1% (41) | 0.1165 | 0.0926 | 1.8031 | 0.0596 |
| 4 | 5% (205) | 0.4524 | 0.4259 | 1.7209 | 0.0655 |
| 4 | 10% (410) | 0.8639 | 0.8335 | 1.7184 | 0.0813 |
| 4 | 50% (2,048) | 3.7214 | 2.8533 | 1.7715 | 0.1704 |
| 16 | 1% (41) | 0.2077 | 0.1869 | 1.6097 | 0.0978 |
| 16 | 5% (205) | 1.0219 | 1.0423 | 1.7353 | 0.1027 |
| 16 | 10% (410) | 1.8732 | 2.0704 | 1.8446 | 0.1351 |
| 16 | 50% (2,048) | 7.3184 | 7.1810 | 1.7890 | 0.2555 |

## Construction and payload at 4,096 nodes

| Degree | NRA state build | NumPy dense build | CSR build | Dense payload | CSR arrays payload | NRA edge-triplet estimate |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | about 8 ms | about 6 ms | about 0.2 ms | 64 MiB | 147,460 bytes | 393,216 bytes |
| 16 | about 34–40 ms | about 6 ms | about 0.5 ms | 64 MiB | 540,676 bytes | 1,572,864 bytes |

Payload numbers are array/edge estimates, not process RSS. The NRA estimate omits Python list, tuple, integer, float, dictionary, and allocator overhead; actual resident memory can be substantially higher. No energy measurement was made.

## Findings

1. **Correctness passed for the measured cases.** All three backends computed the same thresholded outputs after the same source activation batch.
2. **SciPy CSR was the fastest update backend in every measured 4,096-node case.** It was faster than the Python incremental implementation even when only 1% of sources changed.
3. **NRA incremental can beat dense NumPy/BLAS when changes are sparse.** In the degree-4, 25%-active case it was faster than dense recomputation up to the 20% change setting. At 50%, dense recomputation won. For degree 16 the crossover occurred earlier, around 10%.
4. **Sparse output deltas did not change the central result.** They sometimes reduced incremental time modestly, but did not approach CSR.
5. **Construction weakens the NRA case further.** Building the Python incremental state cost roughly 8–40 ms in these cases, compared with about 0.2–0.5 ms to construct CSR from the same edge data. A system that rebuilds or frequently refreshes its graph cannot ignore this cost.
6. **The CSR payload is substantially smaller than dense storage.** However, this is a property of sparse representation, not evidence that the NRA Python object representation is memory-efficient.

## Decision

Do not present the current Python incremental activation primitive as a faster or more memory-efficient alternative to optimized sparse linear algebra. Keep it as a correct experimental implementation of change-driven updates, useful for studying semantics and as a baseline for a compiled kernel.

The next meaningful experiment is not another Python micro-optimization. It is a native/compiled event-update kernel (for example, Numba or Cython if dependency and portability constraints permit), compared with CSR on identical repeated update streams. The compiled implementation must include build cost, steady-state memory, update throughput, and exact equivalence. It should also be tested on changing graph structure, not only changing source activation states.

These are synthetic CI-runner measurements, not production performance claims or evidence of general intelligence.
