# Compiled native activation backend — results

## Validation

GitHub Actions run `49879743692` completed successfully on commit `89cd47570d77e7c563c581388e8d9e66ee53fcb4`.

- The isolated NRA research test stage passed.
- The compiled Numba event activation benchmark completed across its configured size, degree, activity, and change-rate sweep.
- Every benchmark case reported `exact_output_equivalence: true` across the native event kernel, Python incremental implementation, NumPy dense reference, and SciPy CSR reference.
- The native backend test is included in the isolated test command.

The separate full-repository workflow run `49879743852` failed one unrelated existing HippoRAG/ChromaDB test: storage returned count 0 instead of 1 because the installed `tokenizers.Tokenizer` object lacked `enable_truncation`. The run reported 182 passed, 3 skipped, 1 failed. This is not an NRA test failure, but the full repository suite is not green.

## Representative results: 4,096 nodes, 25% initially active

Median update time in milliseconds. Degree 4 means 16,384 edges; degree 16 means 65,536 edges. The native full-output operation returns a full boolean vector; the native sparse-delta operation returns only threshold transitions.

| Degree | Changed fraction | Numba native full output | Numba sparse delta | Python incremental | NumPy dense BLAS | SciPy CSR |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 1% (41) | 0.0394 | 0.0403 | 0.0845 | 1.7102 | 0.0548 |
| 4 | 5% (205) | 0.1719 | 0.1925 | 0.3549 | 1.7317 | 0.0655 |
| 4 | 10% (410) | 0.2978 | 0.2952 | 0.7775 | 1.7523 | 0.0923 |
| 4 | 20% (819) | 0.5876 | 0.6702 | 1.5390 | 1.7814 | 0.1255 |
| 4 | 50% (2,048) | 1.1182 | 1.1512 | 3.2875 | 1.8677 | 0.1717 |
| 16 | 1% (41) | 0.0352 | 0.0471 | 0.1924 | 1.7337 | 0.0948 |
| 16 | 5% (205) | 0.1379 | 0.1504 | 0.7920 | 1.7383 | 0.1160 |
| 16 | 10% (410) | 0.1968 | 0.2493 | 1.4550 | 1.7664 | 0.1350 |
| 16 | 20% (819) | 0.2718 | 0.4285 | 2.6388 | 1.8847 | 0.1686 |
| 16 | 50% (2,048) | 0.4611 | 0.8119 | 6.0317 | 1.9154 | 0.2409 |

## Array payload at 4,096 nodes

| Degree | Numba native arrays | SciPy CSR arrays | Dense matrix |
|---:|---:|---:|---:|
| 4 | 241,672 bytes | 147,460 bytes | 64 MiB |
| 16 | 634,888 bytes | 540,676 bytes | 64 MiB |

These are array payload estimates only. They exclude Python wrappers, process RSS, allocator overhead, and other runtime memory. The native state includes active flags, accumulated scores, outputs, marks, touched-node workspace, and delta workspace, so it is larger than the CSR matrix arrays in these cases.

The benchmark measures Numba native-state construction, but does not currently time CSR construction in the same run. It therefore does not support a full build-cost comparison. The reported first-call field is approximately 0.02–0.03 ms; this should not be treated as a reliable cold JIT compilation measurement until the benchmark explicitly isolates a fresh-process compile.

## Findings

1. **The compiled kernel materially improves on the Python incremental implementation.** At 4,096 nodes and 25% initially active, it is faster across the displayed change rates.
2. **It beats SciPy CSR only in the 1%-changed cases shown.** At 1% changes, native full-output is 0.0394 ms vs 0.0548 ms for CSR at degree 4, and 0.0352 ms vs 0.0948 ms at degree 16. At 5% and above, CSR is faster in these representative cases.
3. **The sparse-delta wrapper is not always the fastest native API.** Converting the kernel's deltas into a Python dictionary adds overhead; native full-output is faster in several cases. A consumer that can use the native delta buffers directly may avoid that wrapper cost.
4. **Native array payload is not smaller than CSR here.** It is about 1.64x CSR at degree 4 and 1.17x at degree 16. Neither estimate is total process RAM.
5. **This is a narrow crossover, not a general win.** It suggests a compiled stateful event update may be useful when only a tiny fraction of sources change repeatedly, but does not establish superiority for general sparse computation.
6. **The graph is synthetic and static.** The benchmark changes source activation states, not graph topology. It does not measure energy, real process RSS, long-running fragmentation, or realistic WISDOM workloads.

## Decision and next experiment

Keep the native kernel as a research primitive, not as a replacement for CSR or a production WISDOM backend.

The next useful test is a fair repeated-stream experiment on realistic KB-derived graphs, including:
- graph sizes and degree distributions sampled from the actual WISDOM knowledge base;
- repeated low-churn and high-churn update streams;
- end-to-end build plus many-update amortization;
- process RSS and allocation tracking;
- direct-buffer delta consumption (without Python dictionary conversion);
- CSR rebuild/update costs measured in the same harness;
- correctness under edge insertion, deletion, and weight changes.

If it cannot beat optimized sparse backends on a workload that matters to WISDOM, stop optimizing this kernel and move the research effort to a different computational primitive.

These are synthetic CI-runner measurements, not production performance claims or evidence of general intelligence.
