"""Confidence-bound pruning for transitive KB inference.

Research-only prototype. It returns only inferred results meeting a caller
threshold and skips expanding paths whose best possible descendant confidence
cannot meet that threshold.
"""
from __future__ import annotations

from typing import Any

from backend.knowledge.knowledge_base import KnowledgeBase


def infer_thresholded(
    kb: KnowledgeBase, subject: str, predicate: str,
    min_result_confidence: float, max_hops: int | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    if not 0.0 <= min_result_confidence <= 1.0:
        raise ValueError("min_result_confidence must be between 0 and 1")
    p = predicate.strip().lower().replace(" ", "_")
    if p not in kb.TRANSITIVE_PREDICATES:
        return [], {"expanded_nodes": 0, "queried_facts": 0, "pruned_paths": 0}
    limit = kb._MAX_HOPS if max_hops is None else max_hops
    if limit < 1:
        raise ValueError("max_hops must be at least 1")

    start = subject.strip().lower()
    visited = {start}
    frontier = [(start, 1.0, [start])]
    derived: dict[str, dict[str, Any]] = {}
    expanded_nodes = queried_facts = pruned_paths = 0

    for hop in range(1, limit + 1):
        next_frontier = []
        for node, confidence, path in frontier:
            expanded_nodes += 1
            facts = kb.query(subject=node, predicate=p, min_confidence=0.3)
            queried_facts += len(facts)
            for fact in facts:
                obj = fact.obj
                new_confidence = confidence * fact.confidence * kb._DECAY_PER_HOP
                rounded_confidence = round(new_confidence, 3)
                if hop > 1:
                    if obj not in derived or new_confidence > derived[obj]["_raw_confidence"]:
                        derived[obj] = {
                            "object": obj,
                            "confidence": rounded_confidence,
                            "hops": hop,
                            "path": path + [obj],
                            "_raw_confidence": new_confidence,
                        }
                if obj not in visited:
                    # Preserve the baseline BFS visited semantics even when
                    # expansion is pruned; a later alternate path must not
                    # revisit a node that the full algorithm marked visited.
                    visited.add(obj)
                    # Every future edge has confidence <= 1 and incurs the
                    # same decay. Therefore this is an upper bound for the
                    # next hop and all descendants.
                    best_next = round(new_confidence * kb._DECAY_PER_HOP, 3)
                    if hop < limit and best_next >= min_result_confidence:
                        next_frontier.append((obj, new_confidence, path + [obj]))
                    else:
                        pruned_paths += 1
        frontier = next_frontier
        if not frontier:
            break

    results = [
        {key: value for key, value in item.items() if key != "_raw_confidence"}
        for item in derived.values()
        if item["confidence"] >= min_result_confidence
    ]
    results.sort(key=lambda item: item["confidence"], reverse=True)
    return results, {
        "expanded_nodes": expanded_nodes,
        "queried_facts": queried_facts,
        "pruned_paths": pruned_paths,
    }


def filter_full_results(results: list[dict[str, Any]], threshold: float):
    return [item for item in results if item["confidence"] >= threshold]
