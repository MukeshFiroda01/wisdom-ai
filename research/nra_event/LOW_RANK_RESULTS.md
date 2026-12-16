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

## CI results (commit cbc7938)

The dedicated NRA workflow completed successfully, including the low-rank tests
and benchmark. Measurements below are from its Ubuntu hosted runner; they are
microbenchmark results, not portable performance guarantees.

### Representative 256 × 256 results, 100-vector batch

| Spectrum | Rank | Mean relative L2 error | Dense batch (ms) | Factor batch (ms) | SVD build (ms) | Build + factor batch (ms) | Payload reduction | FLOP estimate reduction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Flat | 8 | 0.9862 | 0.7588 | 0.5815 | 14.6065 | 15.1880 | 15.97× | 15.97× |
| Flat | 16 | 0.9697 | 0.7775 | 0.6069 | 14.7326 | 15.3396 | 7.98× | 7.98× |
| Flat | 32 | 0.9378 | 0.7491 | 0.6635 | 14.5327 | 15.1962 | 3.99× | 3.99× |
| Flat | 64 | 0.8655 | 0.6628 | 0.7525 | 14.4742 | 15.2268 | 2.00× | 2.00× |
| Decay | 8 | 0.7485 | 0.7280 | 0.5837 | 13.3906 | 13.9742 | 15.97× | 15.97× |
| Decay | 16 | 0.5659 | 0.7319 | 0.6099 | 13.3049 | 13.9147 | 7.98× | 7.98× |
| Decay | 32 | 0.3208 | 0.7284 | 0.6591 | 13.2379 | 13.8970 | 3.99× | 3.99× |
| Decay | 64 | 0.0998 | 0.7441 | 0.7492 | 13.6330 | 14.3822 | 2.00× | 2.00× |

At 128 × 128, the factor path was slower than dense BLAS in all measured
100-vector batches. At 256 × 256, rank 8–32 sometimes showed lower steady-state
batch latency, but the error was large. Rank 64 reduced decay-spectrum error to
about 0.10, but provided no latency win and only about 2× numeric payload/FLOP
reduction.

### Decision

**Truncated SVD is not a viable general NRA compute win in this experiment.**

- Flat-spectrum truncation discards most output signal (relative error roughly
  0.87–0.99 at the tested ranks).
- Decaying spectra are more compressible, but useful accuracy required higher
  ranks; the measured rank-64 case had about 10% relative error.
- SVD construction cost (~13–17 ms) dwarfed a 100-vector query batch
  (~0.6–0.75 ms), so build-plus-query was far slower than dense computation.
- Numeric payload and FLOP reductions are theoretical factor-size estimates;
  they do not imply equivalent wall-clock or process-RAM reductions.
- These are small synthetic matrices. No neural-network weight, transformer,
  task accuracy, process RSS, energy, or online-update benchmark was run.

Next step: test randomized range finding and adaptive rank selection only if
they can avoid paying full SVD cost and maintain a strict error target. Compare
against full SVD, dense BLAS, and any low-rank representation that is already
available before runtime.

## Randomized range-finding follow-up

A second implementation now compares randomized range finding with exact
truncated SVD. It samples a low-dimensional range, applies optional power
iterations, orthogonalizes the basis, and performs a smaller SVD in that basis.
The benchmark reports both methods separately and includes randomized
factorization build cost. Tests check its approximation against exact
truncated-SVD output on a decaying-spectrum matrix and validate invalid inputs.

This follow-up is intended to test whether factorization setup can be reduced.
It is not yet a result: the updated dedicated CI workflow must pass and its
timings/errors must be recorded before drawing a conclusion. Randomized methods
can also fail to capture weak or flat-spectrum directions; oversampling and
power iterations add computation.

## Randomized range-finding CI results (commit ea34530)

The dedicated workflow passed, including randomized-factorization correctness
tests and the expanded benchmark. Representative 256 × 256, 100-vector batch:

| Spectrum | Rank | Mean relative L2 error | Randomized build (ms) | Dense batch (ms) | Factor batch (ms) | Build + factor batch (ms) | Amortized speedup |
|---|---:|---:|---:|---:|---:|---:|---:|
| Flat | 8 | 0.9843 | 1.0132 | 0.6961 | 0.6009 | 1.6141 | 0.43× |
| Decay | 8 | 0.7498 | 1.0858 | 0.7486 | 0.5992 | 1.6850 | 0.44× |
| Decay | 16 | 0.5710 | 1.5161 | 0.7669 | 0.6372 | 2.1533 | 0.36× |
| Decay | 32 | 0.3207 | 2.9151 | 0.7467 | 0.6810 | 3.5961 | 0.21× |
| Decay | 64 | 0.1004 | 6.5909 | 0.7461 | 0.7870 | 7.3779 | 0.10× |

Randomized range finding reduced factorization build time materially versus the
full SVD implementation (for example, roughly 1–6 ms versus 13–17 ms at
256 × 256). However, it did not repay its build cost over the tested 100-query
batch. At rank 8–32, factor-query latency was sometimes 1.1–1.4× faster, but
the approximation error was too high for a convincing useful-quality result.
At rank 64, error was around 10%, and factor-query latency was no faster than
dense BLAS.

At 128 × 128, randomized factor-query latency was slower than dense BLAS across
the tested ranks. Flat-spectrum error remained very high (roughly 0.70–0.99).
Randomized SVD therefore improves setup cost, not the overall conclusion:
**neither exact nor randomized truncated SVD is a practical general compute
win in this experiment.**

These results remain synthetic matrix-vector tests. They do not establish
transformer weight compressibility or end-to-end model speedups.
