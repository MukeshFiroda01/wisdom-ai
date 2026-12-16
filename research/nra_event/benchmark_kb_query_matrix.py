"""Query-shape matrix for WISDOM's selective inverted-index planner.

This extends the original best-case benchmark with single-, two-, and
three-constraint queries, empty results, and both selective and broad matches.
It reuses existing indexes and does not change KnowledgeBase.query().
"""
from __future__ import annotations

import argparse
import json
import statistics
import time

from research.nra_event.benchmark_kb_selective_query import make_kb, selective_query


def query_cases(total: int) -> list[tuple[str, dict]]:
    return [
        ("subject_only", {"subject": "entity_1"}),
        ("predicate_only_common", {"predicate": "common_relation"}),
        ("predicate_only_rare", {"predicate": "rare_relation"}),
        ("object_only", {"obj": "object_1"}),
        ("subject_predicate", {"subject": "entity_1", "predicate": "common_relation"}),
        ("subject_object", {"subject": "entity_1", "obj": "object_1"}),
        ("predicate_object", {"predicate": "common_relation", "obj": "object_1"}),
        ("three_way", {"subject": "entity_1", "predicate": "common_relation", "obj": "object_1"}),
        ("empty_intersection", {"subject": "entity_1", "predicate": "rare_relation", "obj": "object_1"}),
        ("missing_key", {"subject": "not_present", "predicate": "common_relation"}),
    ]


def median_ms(fn, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - start) / 1e6)
    return statistics.median(samples)


def index_sizes(kb, query: dict) -> list[int]:
    sizes = []
    for field, index in (
        ("subject", kb._by_subject),
        ("predicate", kb._by_predicate),
        ("obj", kb._by_object),
    ):
        value = query.get(field)
        if value is not None:
            sizes.append(len(index.get(value.strip().lower(), set())))
    return sizes


def run_case(total: int, repeats: int, seed: int) -> list[dict]:
    rows = []
    for name, query in query_cases(total):
        baseline_kb = make_kb(total, seed)
        candidate_kb = make_kb(total, seed)
        expected = baseline_kb.query(**query)
        actual = selective_query(candidate_kb, **query)
        equivalent = [f.fact_id for f in expected] == [f.fact_id for f in actual]
        if not equivalent:
            raise AssertionError(f"Query planner changed result order or membership: {name}")

        baseline_ms = median_ms(lambda: baseline_kb.query(**query), repeats)
        candidate_ms = median_ms(lambda: selective_query(candidate_kb, **query), repeats)
        sizes = index_sizes(baseline_kb, query)
        rows.append({
            "facts": total,
            "case": name,
            "query": query,
            "result_count": len(expected),
            "index_sizes": sizes,
            "smallest_index_size": min(sizes) if sizes else total,
            "exact_fact_order_equivalence": equivalent,
            "baseline_median_ms": round(baseline_ms, 6),
            "selective_median_ms": round(candidate_ms, 6),
            "speedup": round(baseline_ms / candidate_ms, 3) if candidate_ms else None,
        })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[1000, 10000])
    parser.add_argument("--repeats", type=int, default=20)
    parser.add_argument("--seed", type=int, default=91)
    args = parser.parse_args()
    for i, size in enumerate(args.sizes):
        for row in run_case(size, args.repeats, args.seed + i):
            print(json.dumps(row, sort_keys=True))


if __name__ == "__main__":
    main()
