"""Benchmark repeated exact KB queries with and without result memoization."""
from __future__ import annotations

import argparse
import json
import statistics
import time

from research.nra_event.benchmark_kb_selective_query import make_kb
from research.nra_event.query_memoizer import QueryMemoizer


def median_ms(fn, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - start) / 1e6)
    return statistics.median(samples)


def run_case(total: int, repeats: int, seed: int) -> dict:
    baseline_kb = make_kb(total, seed)
    cached_kb = make_kb(total, seed)
    memo = QueryMemoizer(cached_kb)
    query = {"predicate": "common_relation", "obj": "object_1"}

    baseline_first = baseline_kb.query(**query)
    cached_first = memo.query(**query)
    baseline_ids = [fact.fact_id for fact in baseline_first]
    cached_ids = [fact.fact_id for fact in cached_first]
    if baseline_ids != cached_ids:
        raise AssertionError("Memoizer changed exact query results")

    # Warm the cache once; compare subsequent repeated calls.
    baseline_ms = median_ms(lambda: baseline_kb.query(**query), repeats)
    memo_ms = median_ms(lambda: memo.query(**query), repeats)
    if [fact.fact_id for fact in memo.query(**query)] != [
        fact.fact_id for fact in baseline_kb.query(**query)
    ]:
        raise AssertionError("Memoized result changed after repeated calls")
    if list(cached_kb._facts) != list(baseline_kb._facts):
        raise AssertionError("Memoizer changed KB LRU order")

    return {
        "facts": total,
        "query": query,
        "result_count": len(baseline_ids),
        "predicate_index_size": len(baseline_kb._by_predicate["common_relation"]),
        "exact_result_order": True,
        "exact_lru_order": True,
        "baseline_query_median_ms": round(baseline_ms, 6),
        "memoized_hit_median_ms": round(memo_ms, 6),
        "speedup": round(baseline_ms / memo_ms, 3) if memo_ms else None,
        "cache_stats": memo.stats(),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[1000, 10000])
    parser.add_argument("--repeats", type=int, default=50)
    parser.add_argument("--seed", type=int, default=91)
    args = parser.parse_args()
    print(json.dumps({
        "cases": [
            run_case(size, args.repeats, args.seed + i)
            for i, size in enumerate(args.sizes)
        ],
        "limitations": [
            "Repeated identical queries against a read-mostly in-memory KB.",
            "Writes must pass through QueryMemoizer.store or callers must clear the cache.",
            "Cache-hit timing excludes the one-time miss and does not amortize cache storage.",
            "No process RSS or concurrent access measurement.",
        ],
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
