"""Compare batch ConceptFormation with incremental candidate indexing."""
from __future__ import annotations

import argparse
import json
import statistics
import time
import tracemalloc
from collections import OrderedDict, defaultdict

from backend.knowledge.knowledge_base import Fact, KnowledgeBase
from backend.knowledge.ontology.concept_formation import ConceptFormation
from research.nra_event.incremental_concepts import IncrementalConceptIndex


class OntologyStub:
    def get_concept(self, name):
        return type("Concept", (), {"properties": {}, "domain": "benchmark"})()


def build_facts(categories: int, members: int, properties: int) -> list[Fact]:
    facts = []
    for c in range(categories):
        category = f"category_{c}"
        for m in range(members):
            subject = f"entity_{c}_{m}"
            facts.append(Fact(subject, "is_a", category))
            for p in range(properties):
                facts.append(Fact(subject, f"property_{p}", f"value_{p}", 0.9))
    return facts


def build_kb(facts: list[Fact]) -> KnowledgeBase:
    kb = KnowledgeBase.__new__(KnowledgeBase)
    kb._facts = OrderedDict((f.fact_id, f) for f in facts)
    kb._by_subject = defaultdict(set)
    kb._by_predicate = defaultdict(set)
    kb._by_object = defaultdict(set)
    kb._write_buffer = []
    kb._BUFFER_SIZE = 50
    for f in facts:
        kb._by_subject[f.subject].add(f.fact_id)
        kb._by_predicate[f.predicate].add(f.fact_id)
        kb._by_object[f.obj].add(f.fact_id)
    return kb


def measure(fn, repeats: int) -> dict:
    samples = []
    tracemalloc.start()
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - start) * 1000)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {"median_ms": round(statistics.median(samples), 3),
            "p95_ms": round(sorted(samples)[int(0.95 * (len(samples) - 1))], 3),
            "peak_tracemalloc_bytes": peak}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--categories", type=int, default=10)
    parser.add_argument("--members", type=int, default=100)
    parser.add_argument("--properties", type=int, default=5)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    facts = build_facts(args.categories, args.members, args.properties)
    kb = build_kb(facts)
    ontology = OntologyStub()
    batch = lambda: ConceptFormation()._generalize_properties(kb, ontology)
    build_start = time.perf_counter()
    tracemalloc.start()
    index = IncrementalConceptIndex(facts)
    _, index_peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    index_build_ms = (time.perf_counter() - build_start) * 1000
    incremental = lambda: index.candidates(
        {f"category_{c}" for c in range(args.categories)}
    )
    batch_result = batch()
    incremental_result = incremental()
    batch_values = sorted((x.category, x.property_name, x.property_value,
                           x.confidence, x.instance_count) for x in batch_result)
    inc_values = sorted((x.category, x.property_name, x.property_value,
                         x.confidence, x.instance_count) for x in incremental_result)
    equivalent = batch_values == inc_values
    if not equivalent:
        raise SystemExit("Candidate mismatch: incremental output differs from batch ConceptFormation")
    print(json.dumps({
        "facts": len(facts),
        "categories": args.categories,
        "members_per_category": args.members,
        "properties_per_member": args.properties,
        "exact_candidate_equivalence": equivalent,
        "batch": measure(batch, args.repeats),
        "incremental_query": measure(incremental, args.repeats),
        "incremental_index_build_ms": round(index_build_ms, 3),
        "incremental_index_build_peak_tracemalloc_bytes": index_peak_bytes,
        "note": "Incremental query timing excludes build; build time and peak allocations are reported separately. Neither tracemalloc nor these timings equal process RSS."
    }, indent=2))


if __name__ == "__main__":
    main()
