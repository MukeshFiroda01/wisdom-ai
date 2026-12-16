# Low-rank matrix computation experiment

## Question
Can a dense matrix-vector product be replaced by a truncated low-rank factor
path while trading a controlled amount of output error for less arithmetic,
storage, and query latency?

## Method
The benchmark constructs square matrices with either a flat singular-value
spectrum (hard truncation case) or a decaying spectrum (compressible case).
It computes a truncated SVD, compares dense NumPy/BLAS matrix-vector products
with two-stage factor products, and verifies outputs before timing.

It reports factorization build time, batch query latency, build-plus-query
latency, relative L2 error, numeric payload bytes, and theoretical multiply
estimates. The factorization build is included in the amortized comparison.
No speedup or quality claim is valid outside the tested matrix sizes,
spectra, ranks, hardware, and query counts.

## Important limitations
- This is a matrix-vector microbenchmark, not a transformer or neural-network
  benchmark.
- The matrix is static; no online weight updates or optimizer state are counted.
- NumPy SVD cost and BLAS implementation vary by platform.
- Numeric payload excludes Python/runtime overhead and process RSS.
- FLOP estimates do not predict wall-clock speed by themselves.
- A low-rank synthetic matrix is deliberately compressible; flat spectrum is
  included to expose failure when truncation discards substantial information.
- No claim is made that a small model can generally replace a large model.

## Decision gate
Do not integrate low-rank factors into WISDOM until the method is tested on
real model weights or representative workload matrices, includes memory/RSS
and energy measurements, and beats dense/quantized/structured baselines at an
acceptable quality loss.
