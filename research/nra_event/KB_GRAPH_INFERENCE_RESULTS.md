# WISDOM KB graph inference: adjacency-cache experiment

## Scope

This experiment compares the current KnowledgeBase.infer() breadth-first
traversal, which calls the indexed KnowledgeBase.query() at each visited
node, with a read-only adjacency view built once from those same query
results. It is deliberately isolated: neither production method is changed.

The synthetic graph uses one transitive predicate (is_a), bounded-degree
directed edges, confidence-weighted traversal, cycle protection, four-hop
maximum depth, and the same derived-result/path logic as the existing method.
The candidate adjacency lists are populated using KnowledgeBase.query() so
their per-node fact order and confidence filtering match the baseline.

## Required interpretation

The benchmark reports adjacency build time separately, baseline and cached
query-batch time, build-plus-query total, steady-state and build-amortized
ratios, fact references retained by the cache, and exact output equivalence
before timing.

This is a cache/amortization experiment, not a new reasoning algorithm.
It may trade memory for lower repeated-query latency. The retained fact
references are not process RSS and do not account for Python container
overhead. No energy, RSS, persistence, concurrent-update, or graph-mutation
measurements are claimed.

## Decision gate

Do not integrate the adjacency view into WISDOM unless exact output and path
equivalence holds across cycles, ties, missing nodes, confidence thresholds,
and graph updates; repeated-query gains exceed adjacency construction cost at
realistic query frequencies; memory overhead is measured with process
RSS/tracemalloc and compared with the existing three inverted indexes; cache
invalidation/update costs are included; and the benchmark is rerun on a
representative exported WISDOM graph, not only synthetic ring-like graphs.

A cache that wins only after many repeated queries may still be useful for
stable, frequently traversed subgraphs, but it is not a universal replacement
for indexed traversal.


## LRU semantic boundary

The existing `KnowledgeBase.query()` updates LRU order while iterating a
set of candidate fact IDs. The order is therefore tied to that query's
candidate enumeration. A prebuilt adjacency list has a different ordering,
and faithfully recreating the original LRU touch sequence would require
re-running the indexed candidate query, removing the main traversal saving.

Accordingly, this prototype measures inferred-output equivalence and prevents
stale cached references from resurrecting evicted facts, but it does **not**
claim LRU-order equivalence or drop-in behavioural equivalence. The cache
must not be integrated into production `infer()` as-is. Any future integration
would need an explicit LRU policy decision (or a redesigned deterministic
access policy) and separate correctness/performance evaluation.


## CI benchmark results (commit e991f98)

The dedicated NRA workflow completed successfully. Every graph-cache case
reported exact inferred-output equivalence. Timings are medians from shared
GitHub Actions hardware; interpret small differences cautiously.

Representative 100-query batches:

| Nodes | Degree | Baseline batch (ms) | Cache build (ms) | Cached query batch (ms) | Total incl. build (ms) | Amortized speedup |
|---:|---:|---:|---:|---:|---:|---:|
| 256 | 2 | 2.500 | 0.366 | 1.013 | 1.378 | 1.81x |
| 256 | 8 | 15.138 | 0.885 | 7.341 | 8.226 | 1.84x |
| 1,024 | 2 | 2.109 | 1.902 | 1.057 | 2.959 | 0.71x |
| 1,024 | 8 | 19.573 | 3.921 | 8.759 | 12.680 | 1.54x |
| 4,096 | 2 | 2.642 | 8.762 | 1.172 | 9.934 | 0.27x |
| 4,096 | 8 | 24.689 | 28.753 | 11.341 | 40.094 | 0.62x |

Steady-state cached traversal is about 2.0–2.5x faster in these cases, but
construction dominates at larger graph sizes. At 4,096 nodes, even 100 queries
do not repay the cache build in this experiment. At 256 nodes, 100 queries do.
At 1,024 nodes, amortization depends on graph degree. A single query never
repays construction in the reported sweep.

This is a narrow synthetic result, not an end-to-end WISDOM improvement.
The adjacency cache also does not reproduce the original query() LRU touch
order; exact inferred outputs and stale-eviction filtering are tested, but
full behavioural equivalence is not. Do not integrate it as a transparent
replacement. No process RSS, energy, or dynamic graph-update cost is measured.

## Compact CSR-like adjacency results (commit 80c5f16)

The compact representation stores node offsets, target IDs, and confidence
values in NumPy arrays. The benchmark verifies exact inferred-output
equivalence against `KnowledgeBase.infer()` before timing. It does not update
the production KB and does not reproduce `query()` LRU side effects; this is
an isolated read-only traversal comparison, not a drop-in implementation.

Representative 100-query batches from the dedicated CI run:

| Nodes | Degree | Numeric array payload | Build (ms) | Baseline batch (ms) | Compact batch (ms) | Total incl. build (ms) | Amortized speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 256 | 2 | 8.2 KB | 0.462 | 1.988 | 1.550 | 2.011 | 0.99x |
| 256 | 8 | 26.6 KB | 1.039 | 10.684 | 7.633 | 8.672 | 1.23x |
| 1,024 | 2 | 32.8 KB | 1.366 | 1.496 | 1.146 | 2.512 | 0.60x |
| 1,024 | 8 | 106.5 KB | 3.160 | 11.833 | 7.863 | 11.023 | 1.07x |
| 4,096 | 2 | 131.1 KB | 7.008 | 1.508 | 1.147 | 8.155 | 0.19x |
| 4,096 | 8 | 426.0 KB | 25.500 | 12.719 | 7.860 | 33.359 | 0.38x |

The compact traversal is about 1.3–1.6x faster in steady state in these
representative cases, but construction cost dominates at 4,096 nodes and
degree-2 at 1,024 nodes. It amortizes only narrowly at 256 nodes/degree-8 and
1,024 nodes/degree-8 in this 100-query sweep. The 256-node/degree-2 result is
approximately break-even. A 256-node/degree-2 one-query build measurement was
a large outlier (34.5 ms), so do not use that individual build sample to infer
normal construction cost.

The reported payload is only `indptr + targets + confidences` NumPy array
bytes. It excludes the Python node-name list/dictionary, fact-ID references,
fact objects, allocator overhead, and process RSS. The compact cache still
retains one fact-ID reference per edge. No total-memory or energy advantage
has been established.

## Decision

Do not integrate either object adjacency or compact adjacency into production
inference yet. The compact form is a better candidate for a future
high-reuse, mostly-static graph path, but it needs (1) end-to-end memory/RSS
measurement, (2) incremental update and invalidation costs, (3) a deliberate
LRU/access-order policy, and (4) validation on an exported representative
WISDOM graph. For the current small, disconnected seed KB, these synthetic
graph results do not justify a production change.

## Re-run after cache-build LRU preservation (commit 097f015)

The dedicated workflow passed all graph-cache tests and benchmarks after the
compact cache builder was changed to restore the original KB LRU order. These
measurements supersede the earlier compact-cache timing table for this
corrected implementation. Every tested inference output matched exactly.

100-query batch measurements:

| Representation | Nodes | Degree | Build (ms) | Baseline batch (ms) | Cached batch (ms) | Total (ms) | Amortized speedup |
|---|---:|---:|---:|---:|---:|---:|---:|
| Object adjacency | 256 | 2 | 0.254 | 1.947 | 1.163 | 1.416 | 1.37x |
| Object adjacency | 256 | 8 | 0.749 | 11.887 | 5.976 | 6.725 | 1.77x |
| Object adjacency | 1,024 | 2 | 1.665 | 1.649 | 0.768 | 2.434 | 0.68x |
| Object adjacency | 1,024 | 8 | 4.851 | 21.168 | 11.009 | 15.860 | 1.34x |
| Object adjacency | 4,096 | 2 | 7.412 | 2.240 | 0.739 | 8.151 | 0.27x |
| Object adjacency | 4,096 | 8 | 27.040 | 23.138 | 14.545 | 41.585 | 0.56x |
| Compact arrays | 256 | 2 | 0.600 | 2.074 | 1.596 | 2.196 | 0.94x |
| Compact arrays | 256 | 8 | 1.566 | 12.155 | 7.547 | 9.112 | 1.33x |
| Compact arrays | 1,024 | 2 | 2.007 | 1.537 | 1.119 | 3.126 | 0.49x |
| Compact arrays | 1,024 | 8 | 8.783 | 19.927 | 8.247 | 17.029 | 1.17x |
| Compact arrays | 4,096 | 2 | 10.297 | 1.819 | 1.105 | 11.402 | 0.16x |
| Compact arrays | 4,096 | 8 | 40.503 | 23.583 | 8.437 | 48.940 | 0.48x |

The object and compact representations each win only in selected high-reuse
synthetic cases. Compact arrays do not dominate object adjacency: lower
numeric payload is not enough to guarantee lower construction cost or total
query cost. The graph remains static and synthetic; no RSS/energy, live KB
export, concurrent mutation, or production-path benefit is established.
