# Confidence-bound pruning for transitive KB inference

## Hypothesis
For a caller that only needs inferred results at or above confidence threshold
\(\tau\), paths can be pruned when no possible continuation can reach \(\tau\).

WISDOM's current transitive inference multiplies confidence by each edge
confidence and a fixed per-hop decay (0.9). Stored edge confidence is bounded
by 1.0. Therefore, from a frontier path with confidence \(c\), the maximum
possible confidence after one more hop is \(0.9c\). If its rounded value is
below \(\tau\), no descendant can qualify.

## Prototype
- Research-only function: `infer_thresholded`.
- Keeps the existing predicate allowlist, edge query threshold, breadth-first
  traversal, visited-node behavior, confidence multiplication, rounding,
  result ordering, and hop limit.
- Preserves visited-node marking even for pruned paths so alternate paths do
  not change baseline traversal semantics.
- Compares output against full `KnowledgeBase.infer` filtered to the same
  minimum returned confidence.
- Reports expanded nodes, queried facts and pruned paths.

## Correctness conditions
The bound is valid only while:
1. every edge confidence is at most 1.0;
2. per-hop decay is at most 1.0 and fixed/non-increasing;
3. the requested output threshold is applied to the same rounded confidence
   values returned by the existing inference API;
4. the graph and KB contents do not mutate during the query.

If confidence semantics change, the bound and tests must be revisited.
This is not an exact replacement for callers requiring every inferred result.

## Evaluation
The dedicated NRA workflow tests multiple graph sizes, degrees and thresholds,
then benchmarks full inference plus filtering against thresholded traversal.
No result is claimed until CI completes. Even if it wins, the optimization is
caller-specific: it trades away below-threshold results by explicit request.

## Operational caveat

The prototype intentionally skips some calls to `KnowledgeBase.query`. Those
calls normally update the KB's LRU recency order. Therefore, even with identical
returned inference results, it does **not** preserve future eviction behavior.
The benchmark measures inference output and work, not LRU-state equivalence.
It is not a drop-in production replacement unless the KB's cache-touch policy
is redesigned or equivalent touches are preserved.
