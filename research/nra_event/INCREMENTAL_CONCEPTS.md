# Incremental concept formation experiment

WISDOM's batch ConceptFormation._generalize_properties reconstructs category
membership from all in-memory facts, then calls get_about for every member.
This experiment maintains category membership and property evidence as facts
arrive, so candidate queries can avoid rebuilding those groups.

The implementation:
- Mirrors the batch method's 5-instance, 0.70 mean-confidence and 0.60
  coverage gates, plus its 0.5 evidence-confidence filter.
- Handles properties arriving before category membership.
- Handles replacement/update and explicit fact retraction.
- Emits candidates only; it never mutates WISDOM's ontology.

Validation compares candidate tuples against the actual batch method.
Run:
    python -m pytest tests/research/test_nra_event_incremental_concepts.py -q

Benchmark:
    python -m research.nra_event.benchmark_concepts --categories 10 --members 100 --properties 5

Important: query-only timings exclude incremental index construction. The
index consumes additional memory. End-to-end performance must include build
and update costs and measure RSS, not just tracemalloc. Production integration
also needs a reliable store/update/delete event contract; LRU eviction is not
a semantic deletion because evicted facts remain persisted.


## Benchmark interpretation update

The benchmark now reports an estimated break-even call count and amortized
incremental cost per call at 1, 2, 5, 10, and 50 repeated candidate queries.
It also reports currently live Python-traced allocations after index
construction. These are still not process RSS, and the benchmark does not yet
measure sustained insertion/update throughput or production event-hook costs.
Treat break-even as a rough estimate from median timings, not a deployment
guarantee.
