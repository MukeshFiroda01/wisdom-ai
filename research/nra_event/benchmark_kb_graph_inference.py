"""Compare WISDOM's indexed-query BFS with a prebuilt adjacency view.

This is a read-only research benchmark. It does not alter KnowledgeBase.infer
or production query semantics. The adjacency view is built from the KB's own
query results so per-node edge order, confidence filtering, and traversal
semantics match the existing implementation.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from collections import OrderedDict, defaultdict
from typing import Any

from backend.knowledge.knowledge_base import Fact, KnowledgeBase


def make_graph_kb(nodes: int, degree: int) -> KnowledgeBase:
    kb = KnowledgeBase.__new__(KnowledgeBase)
    kb._facts = OrderedDict()
    kb._by_subject = defaultdict(set)
    kb._by_predicate = defaultdict(set)
    kb._by_object = defaultdict(set)
    kb._write_buffer = []
    kb._BUFFER_SIZE = 50
    for source in range(nodes):
        for offset in range(1, degree + 1):
            target = (source + offset) % nodes
            confidence = 0.55 + ((source * 17 + offset * 13) % 40) / 100
            fact = Fact(
                f"node_{source}", "is_a", f"node_{target}",
                confidence=confidence, source="synthetic_graph",
            )
            kb._facts[fact.fact_id] = fact
            kb._by_subject[fact.subject].add(fact.fact_id)
            kb._by_predicate[fact.predicate].add(fact.fact_id)
            kb._by_object[fact.obj].add(fact.fact_id)
    return kb


def adjacency_infer(
    adjacency: dict[str, list[Fact]],
    subject: str,
    max_hops: int = 4,
    kb: KnowledgeBase | None = None,
) -> list[dict[str, Any]]:
    start = subject.strip().lower()
    visited = {start}
    frontier = [(start, 1.0, [start])]
    derived: dict[str, dict[str, Any]] = {}
    for hop in range(1, max_hops + 1):
        next_frontier = []
        for node, confidence, path in frontier:
            for fact in adjacency.get(node, ()):
                # Match KnowledgeBase.query()'s LRU side effect. A cached
                # traversal that skips this would change eviction behaviour.
                if kb is not None:
                    # Respect LRU eviction: a cached reference must not make
                    # an evicted fact visible to inference.
                    if fact.fact_id not in kb._facts:
                        continue
                    kb._facts.move_to_end(fact.fact_id)
                obj = fact.obj
                new_confidence = confidence * fact.confidence * 0.9
                if obj not in derived or new_confidence > derived[obj]["confidence"]:
                    derived[obj] = {
                        "object": obj,
                        "confidence": round(new_confidence, 3),
                        "hops": hop,
                        "path": path + [obj],
                    }
                if obj not in visited:
                    visited.add(obj)
                    next_frontier.append((obj, new_confidence, path + [obj]))
        frontier = next_frontier
        if not frontier:
            break
    return sorted(
        [item for item in derived.values() if item["hops"] > 1],
        key=lambda item: item["confidence"],
        reverse=True,
    )


def build_adjacency(kb: KnowledgeBase) -> dict[str, list[Fact]]:
    adjacency = {}
    for subject in list(kb._by_subject):
        facts = kb.query(subject=subject, predicate="is_a", min_confidence=0.3)
        if facts:
            adjacency[subject] = facts
    return adjacency


def median_ms(fn, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - start) / 1e6)
    return statistics.median(samples)


def run_case(nodes: int, degree: int, query_count: int, repeats: int) -> dict:
    kb = make_graph_kb(nodes, degree)
    roots = [f"node_{(i * 97) % nodes}" for i in range(query_count)]
    initial_lru = list(kb._facts)
    build_start = time.perf_counter_ns()
    adjacency = build_adjacency(kb)
    build_ms = (time.perf_counter_ns() - build_start) / 1e6
    # Cache construction uses query(), which touches LRU. Exclude that setup
    # side effect from the measured runtime state.
    kb._facts = OrderedDict((fid, kb._facts[fid]) for fid in initial_lru)

    for root in roots:
        baseline_kb = make_graph_kb(nodes, degree)
        candidate_kb = make_graph_kb(nodes, degree)
        candidate_kb._facts = OrderedDict(
            (fid, candidate_kb._facts[fid]) for fid in initial_lru
        )
        expected = baseline_kb.infer(root, "is_a", max_hops=4)
        actual = adjacency_infer(adjacency, root, max_hops=4, kb=candidate_kb)
        if expected != actual:
            raise AssertionError(f"Adjacency inference mismatch for {root}")
        if list(baseline_kb._facts) != list(candidate_kb._facts):
            raise AssertionError(f"LRU order mismatch for {root}")

    baseline_ms = median_ms(
        lambda: [kb.infer(root, "is_a", max_hops=4) for root in roots],
        repeats,
    )
    candidate_ms = median_ms(
        lambda: [adjacency_infer(adjacency, root, max_hops=4, kb=kb) for root in roots],
        repeats,
    )
    total_candidate_ms = build_ms + candidate_ms
    return {
        "nodes": nodes,
        "edges": nodes * degree,
        "degree": degree,
        "queries_per_batch": query_count,
        "max_hops": 4,
        "build_ms": round(build_ms, 4),
        "baseline_query_batch_ms": round(baseline_ms, 4),
        "adjacency_query_batch_ms": round(candidate_ms, 4),
        "adjacency_build_plus_query_ms": round(total_candidate_ms, 4),
        "steady_state_speedup": round(baseline_ms / candidate_ms, 3) if candidate_ms else None,
        "amortized_speedup_including_build": round(baseline_ms / total_candidate_ms, 3) if total_candidate_ms else None,
        "adjacency_fact_references": sum(len(items) for items in adjacency.values()),
        "exact_output_equivalence": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--nodes", nargs="+", type=int, default=[256, 1024, 4096])
    parser.add_argument("--degrees", nargs="+", type=int, default=[2, 8])
    parser.add_argument("--query-counts", nargs="+", type=int, default=[1, 10, 100])
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    for nodes in args.nodes:
        for degree in args.degrees:
            for query_count in args.query_counts:
                print(json.dumps(
                    run_case(nodes, degree, query_count, args.repeats),
                    sort_keys=True,
                ))


if __name__ == "__main__":
    main()
