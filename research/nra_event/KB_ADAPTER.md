# NRA × WISDOM KnowledgeBase adapter experiment

WISDOM already has a symbolic KnowledgeBase: facts are normalized
(subject, predicate, object) triples, held in RAM with inverted indexes for
subject, predicate, and object. It supports confidence filtering, bounded LRU
residency, JSONL persistence, and bounded transitive inference for a small set
of predicates. This is a strong existing baseline, not a blank slate.

This adapter builds an event index keyed by (subject, predicate), then visits
only matching outgoing facts during transitive inference. It reproduces the
existing KnowledgeBase.infer output contract, including confidence decay,
path, hop count, cycle protection, and exclusion of directly stored one-hop
facts.

Run:
    pytest tests/research/test_nra_event_kb_adapter.py -q

Research question:
Can a compact event-oriented representation preserve the exact inference
semantics while improving actual RAM, latency, and update cost compared with
WISDOM's existing indexed KnowledgeBase?

Important:
- The current KB is already indexed; do not compare against a naive full scan.
- The adapter currently duplicates a subset of KB state. This may increase
  total RAM and is not automatically an optimization.
- Exact output equivalence is the first gate. Next measure build/update costs,
  steady-state memory (RSS), query latency, and throughput over real KB sizes.
- Compare against KnowledgeBase.infer itself, not only a synthetic dense scan.
- Keep this research adapter isolated; do not route production reasoning through
  it until measurements show a real advantage.
