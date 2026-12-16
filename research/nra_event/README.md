# NRA Event-Driven Primitive — Research Track 0

## Research question
Can useful learned computation be performed by visiting only activated local
relationships, rather than scanning dense state or multiplying dense matrices?

This prototype learns sparse source-to-target co-activation edges. Prediction
propagates activity only along edges connected to active sources. A deliberately
dense reference implements the same learned weights and threshold. Predictions
must match exactly before efficiency comparisons are accepted.

## What this establishes
- A narrow associative transition task can be implemented without matrix multiplication.
- The experiment records active-edge visits, dense multiply terms, wall time,
  and Python-traced peak allocation.
- It does not establish reasoning, causal understanding, general learning,
  or superiority to optimized sparse linear algebra.
- The dense reference is transparent, not a tuned BLAS/GPU baseline.
- Python-traced allocation is not total process RSS; compact payload estimates
  omit Python object overhead.

## Run
    python -m research.nra_event.benchmark --sizes 128 256 512 --active 8 --degree 4
    pytest tests/research/test_nra_event.py -q

## Falsifiable hypotheses
1. With fixed active count and bounded out-degree, event visits grow with
   active edges, not with total state size squared.
2. At low activity and density, stored edge payload is smaller than a dense
   N-by-N float32 matrix.
3. Python dictionaries may lose on wall-clock time at small sizes. This is a
   valid negative result.
4. Increasing activity or edge density should erase the advantage.

## Required next baselines
Compare with optimized NumPy BLAS dense matvec and SciPy CSR sparse matvec;
then test non-stationary transitions, forgetting, uncertainty, held-out
compositional generalization, process RSS, and energy on identical hardware.


## Baseline correction

The dense reference now uses a contiguous packed float32 array (4 bytes per
weight), rather than a Python list-of-lists. The report includes a theoretical
packed sparse payload estimate (8 bytes per edge plus a 4-byte-per-node row
offset estimate) and the dense float32 payload (4*N*N bytes). These estimates
exclude dictionary/object overhead; tracemalloc reports measured temporary
Python allocations during prediction, not full resident memory. The dense
kernel remains a transparent Python loop and must not be presented as a
competitive BLAS/GPU benchmark.


## Optimized kernel baseline

The original dense reference is a transparent Python loop and is not a fair
performance baseline. `benchmark_kernels.py` now compares the same float32
weighted adjacency operation across:

- Event-driven Python traversal over active source rows.
- NumPy dense matrix-vector multiplication (BLAS-backed where NumPy is built
  with BLAS).
- SciPy CSR sparse matrix-vector multiplication.

All three must produce exactly the same thresholded output before timings are
reported. Build/index construction is measured separately from repeated
inference. The benchmark reports graph density, active fraction, event edge
visits, CSR nonzeros, dense payload bytes, and CSR array payload bytes.

Run:
    python -m research.nra_event.benchmark_kernels --sizes 256 512 1024 --degree 8 --active 8 --repeats 7

Limitations:
- Event index storage uses Python objects; its real RSS can be much larger than
  the compact edge payload estimate.
- NumPy/BLAS and SciPy results depend on installed libraries and hardware.
- CSR matvec visits its stored nonzeros; the event method visits only edges
  from active sources. This difference is intentional and is reported.
- The benchmark uses a static graph and one-hop thresholded activation. It
  does not establish a learning or reasoning advantage.
- CI runs only a small correctness/performance smoke benchmark. No timing
  threshold is enforced because shared-runner timing is noisy.
