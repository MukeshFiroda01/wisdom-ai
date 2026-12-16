# WISDOM KB overlay — decision note

## Result

The proposed second `(subject, predicate)` index is not currently justified as an inference optimization.

WISDOM's existing `KnowledgeBase` already maintains:
- `_by_subject[subject]`
- `_by_predicate[predicate]`
- `_by_object[object]`

Its `query(subject, predicate)` intersects the subject and predicate candidate sets, filters confidence, updates LRU order, and sorts by confidence. `infer()` repeatedly calls this indexed query during bounded breadth-first traversal.

A separate composite index duplicates candidate membership. It also risks changing stable tie ordering and LRU behavior. The initial overlay implementation did not exactly reproduce the base KB's result ordering. A later implementation preserved output ordering by using the base indexes, which bypassed the overlay index and invalidated the claimed traversal-count benefit.

## Engineering decision

The adapter now delegates directly to `KnowledgeBase.infer()`. It remains only as a correctness/control path for the benchmark and tests. It is not a new NRA inference engine and must not be described as faster.

The benchmark can still quantify the cost of constructing and calling this adapter, but it cannot establish a speedup. The useful negative result is architectural: adding a redundant index on top of an already indexed KB is unlikely to help unless it changes the query plan or data layout in a measured way.

## Next experiment

Do not spend more time tuning this duplicate index. The next KB experiment should compare genuinely different execution plans on identical workloads:

1. Existing `KnowledgeBase.infer()` as the semantic reference.
2. A compiled traversal over packed CSR-like adjacency arrays, including the one-time conversion/build cost.
3. Optionally a compact per-subject adjacency representation with no duplicate predicate intersection if the workload is predicate-homogeneous.

Correctness must include exact inferred objects, confidence, hop count, paths, and tie ordering, plus confidence updates, insertions, deletions, cycles, and LRU eviction. Report cold build, steady-state query, repeated-query amortization, process RSS, and persistent payload separately.

## Scope and limitation

The current benchmark graph is synthetic. The committed seed KB profile contains 105 facts, but that profile is not the user's live or private KB. No claim is made about production WISDOM performance.
