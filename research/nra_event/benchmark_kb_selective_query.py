"""Benchmark a selective-index query plan against WISDOM's existing KB.query.

The candidate plan starts from the smallest available inverted-index set.
The baseline always starts from the subject set, then intersects predicate
and object sets. This experiment is query-only: infer() tie/path semantics
are intentionally not changed.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from collections import OrderedDict, defaultdict

from backend.knowledge.knowledge_base import Fact, KnowledgeBase


def make_kb(total: int, seed: int) -> KnowledgeBase:
    rng = random.Random(seed)
    kb = KnowledgeBase.__new__(KnowledgeBase)
    kb._facts = OrderedDict()
    kb._by_subject = defaultdict(set)
    kb._by_predicate = defaultdict(set)
    kb._by_object = defaultdict(set)
    kb._write_buffer = []
    kb._BUFFER_SIZE = 50
    # Deliberately skew the indexes: many facts per subject, few per object.
    for i in range(total):
        subject = f"entity_{i % max(1, total // 10)}"
        predicate = "common_relation" if i % 10 else "rare_relation"
        obj = f"object_{i % max(1, total // 100)}"
        confidence = 0.31 + (i / max(total, 1)) * 0.68
        fact = Fact(subject, predicate, obj, confidence)
        kb._facts[fact.fact_id] = fact
        kb._by_subject[fact.subject].add(fact.fact_id)
        kb._by_predicate[fact.predicate].add(fact.fact_id)
        kb._by_object[fact.obj].add(fact.fact_id)
    return kb


def selective_query(
    kb: KnowledgeBase,
    subject: str | None = None,
    predicate: str | None = None,
    obj: str | None = None,
    min_confidence: float = 0.3,
) -> list[Fact]:
    s = subject.strip().lower() if subject else None
    p = predicate.strip().lower() if predicate else None
    o = obj.strip().lower() if obj else None
    indexes = []
    if s is not None:
        indexes.append(kb._by_subject.get(s, set()))
    if p is not None:
        indexes.append(kb._by_predicate.get(p, set()))
    if o is not None:
        indexes.append(kb._by_object.get(o, set()))
    if not indexes:
        candidates = set(kb._facts)
    else:
        smallest = min(indexes, key=len)
        candidates = set(smallest)
        for index in indexes:
            if index is not smallest:
                candidates.intersection_update(index)
    results = []
    for fid in candidates:
        fact = kb._facts.get(fid)
        if fact and fact.confidence >= min_confidence:
            kb._facts.move_to_end(fid)
            results.append(fact)
    return sorted(results, key=lambda fact: fact.confidence, reverse=True)


def median_ms(fn, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - start) / 1e6)
    return statistics.median(samples)


def run_case(total: int, repeats: int, seed: int) -> dict:
    kb = make_kb(total, seed)
    # A selective object predicate intersection: baseline begins with the
    # larger predicate index, while the candidate begins with the smaller
    # object index.
    query = {"predicate": "common_relation", "obj": "object_0"}
    baseline = kb.query(**query)
    candidate = selective_query(kb, **query)
    equivalent = [f.fact_id for f in baseline] == [f.fact_id for f in candidate]
    if not equivalent:
        raise AssertionError("Selective query changed result order or membership")
    baseline_ms = median_ms(lambda: kb.query(**query), repeats)
    candidate_ms = median_ms(lambda: selective_query(kb, **query), repeats)
    return {
        "facts": total,
        "query": query,
        "result_count": len(baseline),
        "exact_fact_order_equivalence": equivalent,
        "kb_query_median_ms": round(baseline_ms, 6),
        "selective_query_median_ms": round(candidate_ms, 6),
        "speedup": round(baseline_ms / candidate_ms, 3) if candidate_ms else None,
        "baseline_candidate_index_size": len(kb._by_predicate["common_relation"]),
        "selective_candidate_index_size": len(kb._by_object["object_0"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[1000, 10000])
    parser.add_argument("--repeats", type=int, default=30)
    parser.add_argument("--seed", type=int, default=91)
    args = parser.parse_args()
    for i, size in enumerate(args.sizes):
        print(json.dumps(run_case(size, args.repeats, args.seed + i), sort_keys=True))


if __name__ == "__main__":
    main()
