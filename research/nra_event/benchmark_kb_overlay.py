"""Benchmark WISDOM's real KB inference against the NRA event-index overlay.

This is a controlled synthetic workload with the same Fact and KnowledgeBase
implementations used by WISDOM. It is not a benchmark of private live KB data.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
import tracemalloc
from collections import OrderedDict, defaultdict

from backend.knowledge.knowledge_base import Fact, KnowledgeBase
from research.nra_event.kb_adapter import EventIndexedKB


def make_kb(facts: list[Fact]) -> KnowledgeBase:
    kb = KnowledgeBase.__new__(KnowledgeBase)
    kb._facts = OrderedDict()
    kb._by_subject = defaultdict(set)
    kb._by_predicate = defaultdict(set)
    kb._by_object = defaultdict(set)
    kb._write_buffer = []
    kb._BUFFER_SIZE = 50
    for fact in facts:
        fid = fact.fact_id
        kb._facts[fid] = fact
        kb._by_subject[fact.subject].add(fid)
        kb._by_predicate[fact.predicate].add(fid)
        kb._by_object[fact.obj].add(fid)
    return kb


def make_facts(total: int, seed: int, branching: int = 3, depth: int = 4) -> list[Fact]:
    rng = random.Random(seed)
    facts: list[Fact] = []
    # Connected component that makes inference do useful work.
    frontier = ["root"]
    serial = 0
    for _ in range(depth):
        next_frontier = []
        for parent in frontier:
            for _ in range(branching):
                child = f"node_{serial}"
                serial += 1
                facts.append(Fact(parent, "is_a", child, rng.uniform(0.7, 1.0)))
                next_frontier.append(child)
        frontier = next_frontier
    # Unrelated facts create realistic index pressure without affecting root inference.
    while len(facts) < total:
        i = len(facts)
        facts.append(
            Fact(f"noise_subject_{i}", "is_a", f"noise_object_{rng.randrange(max(total, 1))}",
                 rng.uniform(0.3, 1.0))
        )
    return facts


def median_ms(fn, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - start) / 1e6)
    return statistics.median(samples)


def run_case(total: int, repeats: int, seed: int) -> dict:
    facts = make_facts(total, seed)
    kb = make_kb(facts)

    tracemalloc.start()
    start = time.perf_counter_ns()
    overlay = EventIndexedKB(kb)
    build_ms = (time.perf_counter_ns() - start) / 1e6
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    baseline = kb.infer("root", "is_a", max_hops=4)
    candidate = overlay.infer("root", "is_a", max_hops=4)
    equivalent = baseline == candidate
    if not equivalent:
        raise AssertionError("Event overlay changed WISDOM inference output")

    base_ms = median_ms(lambda: kb.infer("root", "is_a", max_hops=4), repeats)
    overlay.edge_visits = 0
    overlay_ms = median_ms(lambda: overlay.infer("root", "is_a", max_hops=4), repeats)
    visits = overlay.edge_visits // repeats

    return {
        "facts": total,
        "connected_component_facts": (3 ** 5 - 3) // 2,
        "query": "root/is_a, max_hops=4",
        "repeats": repeats,
        "exact_output_equivalence": equivalent,
        "kb_infer_median_ms": round(base_ms, 6),
        "event_overlay_median_ms": round(overlay_ms, 6),
        "overlay_build_ms": round(build_ms, 6),
        "overlay_peak_traced_build_bytes": peak,
        "event_edge_visits_per_query": visits,
        "speedup_vs_kb_infer": round(base_ms / overlay_ms, 3) if overlay_ms else None,
        "break_even_queries_vs_build": (
            round(build_ms / (base_ms - overlay_ms), 2) if base_ms > overlay_ms else None
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[1000, 10000])
    parser.add_argument("--repeats", type=int, default=15)
    parser.add_argument("--seed", type=int, default=73)
    args = parser.parse_args()
    for i, size in enumerate(args.sizes):
        print(json.dumps(run_case(size, args.repeats, args.seed + i), sort_keys=True))


if __name__ == "__main__":
    main()
