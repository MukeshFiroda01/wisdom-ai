# Profile-calibrated activation backend planner — results

## Latest validated run

On commit `3e8015d765ec799e61eda3cf056a34997de6b9b6`, the dedicated NRA workflow completed successfully, including the planner benchmark. All 16 held-out cases had exact output equivalence across backends.

- 32 calibration cases (256 and 1,024 nodes).
- 16 held-out cases (4,096 nodes).
- The fitted planner selected SciPy CSR in all 16 held-out cases.
- Planner mean regret: **1.2499×**; median: **1.0000×**; worst: **2.747×**.
- Fixed SciPy CSR baseline: **identical regret** (mean 1.2499×, median 1.0000×, worst 2.747×).

Regret is selected-backend latency divided by the fastest measured backend latency for that exact case. A value of 1.0 means the selected backend matched the measured winner.

## Fixed-backend comparison

| Fixed backend | Mean regret | Median regret | Worst regret |
|---|---:|---:|---:|
| SciPy CSR | 1.2499× | 1.0000× | 2.747× |
| Numba native full output | 3.6719× | 2.8371× | 8.4765× |
| Numba native sparse delta | 4.4430× | 3.5009× | 9.7845× |
| NumPy dense BLAS | 28.3701× | 21.2714× | 74.0904× |

**Decision: reject the learned planner in its current form.** It collapsed to the same choice as always-SciPy-CSR and provided no measured advantage. The 2.747× worst regret is timing-sensitive and reflects the narrow low-activity regime where native Numba sometimes wins. Do not integrate this selector into WISDOM.

## What this teaches us

A model that predicts backend latency is not automatically useful. If one backend wins most of the workload distribution, a learned router adds complexity without value. Any future router must beat the best fixed policy on a genuinely shifted workload distribution and after build, warm-up, switching, memory and measurement costs.

## Limitations

- Synthetic fixed-topology activation graphs only.
- Training and test use the same graph generator family; only graph size is held out.
- Build, compilation, warm-up and backend switching costs are excluded.
- Memory constraints use estimated numeric payload, not process RSS.
- No energy, concurrency, tail-latency or end-to-end WISDOM workload is measured.
- Three timing repeats on shared CI hardware are noisy.

## Next experiment

The next higher-upside direction is not another fitted selector. It is exact reuse of prior work: bounded query-result memoization with write invalidation and LRU-semantic preservation, benchmarked against the existing indexed KB query path. This can eliminate repeated set intersections when the same query is asked repeatedly, but only for read-mostly workloads and only if cache maintenance costs are accounted for.
