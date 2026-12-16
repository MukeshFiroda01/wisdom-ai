# NRA/WISDOM: resource-adaptive computation architecture

## Research objective

Build a system that minimizes total cost for a requested result, not one that
blindly minimizes matrix multiplications. The objective is multi-dimensional:

- quality and calibrated reliability;
- time-to-first-useful-result and total latency;
- throughput under concurrency;
- peak and persistent RAM;
- persistent storage and bytes moved;
- energy and hardware utilization;
- build, update, cache-warmup and amortization costs.

There is no single winner across all workloads. Dense matrix multiplication is
often excellent on GPUs; sparse or incremental algorithms win only when
structure, sparsity, update locality and hardware justify them. The architecture
must select computation from measured costs and correctness constraints.

## Proposed architecture

### 1. Task contract and quality target

Every request is converted into a task contract:
- output type and acceptance test;
- exactness or approximation tolerance;
- confidence/reliability threshold;
- latency deadline;
- RAM/storage/energy budget;
- whether the task is one-shot, repeated, streaming or stateful.

The planner cannot trade away correctness silently. Approximate routes require
an explicit error budget and a verification/fallback path.

### 2. Representation plane

Store each kind of information in the representation that best fits its use:

| Representation | Intended use | Candidate techniques |
|---|---|---|
| Dense tensors | high utilization, regular arithmetic | BLAS, fused kernels, quantized blocks |
| Sparse CSR/CSC/COO | static sparse linear algebra | compressed indices, block sparsity |
| Event/adjacency state | low-rate changes, local propagation | incremental updates, native event kernels |
| Symbolic graph | relations, provenance, compositional queries | indexes, differential maintenance |
| Hypervectors / VSA | approximate binding, similarity and compositional codes | binary/bipolar vectors, bundling, cleanup memory |
| Recurrent state | temporal streams and long histories | SSMs, gated state updates, fast weights |
| Episodic memory | exact past evidence and retrieval | chunked store, locality-sensitive search, deduplication |
| Parametric model | broad fuzzy mapping and generation | compact neural model, quantization, distillation |

Do not force all information into one giant dense latent matrix. Do not assume
that symbolic or sparse representations are always smaller: metadata and
pointer overhead can dominate.

### 3. Execution plane

Maintain a portfolio of semantically equivalent implementations where useful:
- dense BLAS/GPU;
- optimized sparse CSR;
- compiled sparse/event kernels;
- incremental delta maintenance;
- retrieval/index lookup;
- low-rank or sketch-based approximation;
- cached or precomputed result paths.

The execution planner selects one using calibrated latency and memory profiles.
Backend construction and warm-up costs must be amortized over expected reuse.
A backend that is fast only after expensive setup is not automatically a win.

### 4. Adaptive control plane

Use a cheap first pass to estimate:
- task difficulty and uncertainty;
- expected information gain from another computation;
- whether a new result can change the decision;
- cost of each available next operation.

Stop when the expected benefit is below its cost, subject to a minimum
reliability contract. Use anytime execution: return a valid provisional result,
then refine only when additional work is justified.

This must be trained/evaluated without oracle leakage. Difficulty features must
be available before the expensive operation; test on held-out task families.

### 5. Memory plane

Use explicit memory tiers with distinct lifetimes and semantics:
- working state: small, fast, disposable;
- episodic evidence: exact observations with provenance;
- semantic knowledge: deduplicated entities, relations and abstractions;
- procedural memory: learned routines, query plans and reusable skills;
- model parameters: compact learned priors;
- caches: disposable accelerators with explicit invalidation.

Track bytes and retrieval/update costs for every tier. Apply deduplication,
content-addressing, quantization and compression only after measuring their
decode, lookup and update costs. Never confuse compressed payload size with
process RSS.

### 6. Learning plane

Candidate learning methods should be task-specific and composable:
- online/incremental learning for changing data;
- predictive coding/residual learning for unresolved error;
- causal models where interventions are available;
- compositional relation learning for symbolic transfer;
- HDC/VSA for robust low-precision symbolic association;
- SSM/fast-weight state for streams;
- small neural models for smooth generalization;
- distillation and quantization for deployment.

No candidate is promoted because it sounds brain-like or mathematically novel.
It must beat a strong baseline on quality at equal or lower resource cost.

### 7. Verification and safety plane

Every route has:
- exact or bounded-error correctness tests;
- calibration and out-of-distribution checks;
- provenance and confidence;
- fallback to a trusted implementation;
- resource accounting;
- deterministic reproduction metadata.

A speed improvement that changes cache eviction, output ordering, update
semantics or future behavior is not a drop-in optimization.

## Global objective

Treat resource selection as constrained optimization, not a single score:

minimize (latency, peak_RSS, persistent_bytes, energy, compute_ops)

subject to:
- quality >= required_quality;
- reliability >= required_reliability;
- memory <= budget;
- deadline <= limit;
- semantics and provenance preserved.

Report Pareto frontiers rather than hiding trade-offs inside one weighted score.
For a chosen operating point, record all assumptions and the hardware/software
stack.

## Mandatory benchmark protocol

1. Same input, output contract, data split and seed across backends.
2. Exact output parity before timing when exactness is claimed.
3. Quality/error plus confidence intervals on held-out data.
4. Separate construction, compilation, warm-up, update, query and end-to-end.
5. Measure peak process RSS, persistent bytes, bytes moved and energy where
   hardware permits; payload estimates are supplementary only.
6. Report cold and warm runs, batch sizes, concurrency and tail latency.
7. Compare with optimized libraries and current best task-specific baselines.
8. Include one-shot and repeated-use regimes.
9. Evaluate updates, deletions, distribution shift and adversarial worst cases.
10. Keep negative results and do not promote synthetic results to model claims.

## Current implementation status

Implemented research primitives include incremental concepts, relation
composition, incremental activation, sparse output deltas, Numba event kernels,
KB query planning, graph adjacency caches, exact/randomized low-rank matrix
benchmarks and confidence-bound inference pruning.

A profile-calibrated activation backend selector has now been added. It fits
latency models from measured workload profiles and chooses among native sparse
delta, native full-output, NumPy dense BLAS and SciPy CSR under a numeric-payload
memory budget. Its held-out size benchmark is pending. It currently excludes
backend build costs and process RSS; it is not yet a production runtime.

## What would count as a real breakthrough

A credible result would show, on several non-synthetic task families and held-out
data, that a resource-adaptive combination:
- preserves or improves task quality and reliability;
- reduces end-to-end latency and peak RSS, not just arithmetic estimates;
- reduces persistent storage and bytes moved;
- remains advantageous after build, compilation, cache and routing costs;
- beats strong dense, sparse, recurrent, retrieval and hybrid baselines;
- generalizes across hardware and workload distributions.

The goal is not to declare transformers obsolete. It is to demonstrate where
they are wasteful, replace those paths with cheaper computation, and retain a
neural fallback where it is genuinely best.

## Literature anchors

These sources motivate directions; they do not validate this implementation:

- [I/O for LLM inference: a survey of storage and memory bottlenecks (2026)](https://link.springer.com/article/10.1007/s10462-026-11651-1) — separates weight, KV-cache and activation I/O; emphasizes roofline and bottleneck migration.
- [On-device LLMs: model compression and system optimization (2026)](https://link.springer.com/article/10.1007/s10462-026-11538-1) — surveys quantization, pruning, distillation, runtime, KV-cache and memory trade-offs.
- [Differential dataflow (CIDR 2013)](https://www.microsoft.com/en-us/research/publication/differential-dataflow/) — incrementally maintains nested iterative computations.
- [Hyperdimensional computing for stochastic computation and symbolic AI (2024)](https://link.springer.com/article/10.1186/s40537-024-01010-8) — compositional high-dimensional representations and low-precision operations.
- [Classification using hyperdimensional computing: review (2025)](https://link.springer.com/article/10.1007/s10462-025-11181-2) — comparative review and benchmarking limitations.
- [Timely dataflow and incremental iterative processing (2016)](https://research.google/pubs/incremental-iterative-data-processing-with-timely-dataflow/) — stateful incremental execution.
- [Mamba: Linear-Time Sequence Modeling with Selective State Spaces (2023)](https://arxiv.org/abs/2312.00752) — recurrent state-space alternative for sequence processing.

The most important synthesis is to treat the model as one compute backend among
several, and treat memory traffic, update locality, reuse horizon and quality
constraints as first-class planner inputs.
