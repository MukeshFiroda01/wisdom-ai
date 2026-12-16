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
