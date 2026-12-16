# WISDOM KB seed profile for NRA experiments

## Source and scope

Profiled the branch-tracked seed file `data/kb/knowledge_base.jsonl` from the NRA research branch. This is the committed seed dataset, not a claim about the user's live/local KB or deployed runtime data.

## Observed structure

- Facts: 105
- Unique subjects: 96
- Unique objects: 98
- Distinct predicates: 69
- Sources: `common_sense_seed` only
- Facts using WISDOM's current transitive-inference allowlist (`is_a`, `part_of`, `located_in`, `type_of`, `subclass_of`): 0

Most frequent predicates include `need` (7), `causes` (6), `prevents` (4), `increases` (4), and `improves` (3). The seed is mostly a collection of isolated semantic statements rather than a connected transitive graph.

## Implications

1. The committed seed is too small and too weakly connected to establish a meaningful performance advantage for transitive event traversal.
2. A benchmark using only this file would mostly measure index setup and empty/short queries, not the intended graph computation.
3. Existing adapter tests correctly use controlled synthetic transitive chains to test semantics, but those chains must not be described as real WISDOM data.
4. The KnowledgeBase implementation already uses subject, predicate, and object inverted indexes, has a configured 10,000-fact in-memory cap, and persists JSONL. Any NRA comparison must include that existing indexing and LRU behavior rather than compare against a naive scan.
5. The live runtime KB may contain additional local facts not present in this tracked seed. It was not accessible from the repository snapshot and was not inspected.

## Next data gate

Before claiming relevance to WISDOM, obtain a privacy-safe aggregate export of the live KB (counts and graph statistics, not raw personal facts), or generate a controlled workload with clearly stated synthetic provenance. Measure connected-component sizes, degree distributions, transitive-predicate coverage, edge churn, and confidence distribution. Then compare the existing KnowledgeBase inference path, the NRA overlay, and CSR/native implementations on the same workload, including index construction, updates, evictions, RSS, and query latency.

No live or private KB contents were read. This profile covers only the committed 105-fact seed file.
