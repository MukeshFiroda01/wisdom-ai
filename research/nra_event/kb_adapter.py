"""Experimental event-indexed adapter for WISDOM's symbolic KnowledgeBase.

The adapter consumes Fact-like records without modifying the production KB.
It intentionally reproduces KnowledgeBase.infer semantics for the supported
transitive predicates so that performance can be compared without changing
what is inferred.
"""
from __future__ import annotations
from collections import defaultdict, deque
from typing import Iterable, Any

class EventIndexedKB:
    TRANSITIVE_PREDICATES = {"is_a", "part_of", "located_in", "type_of", "subclass_of"}
    DECAY_PER_HOP = 0.9

    def __init__(self, facts: Iterable[Any]):
        # Keyed by (subject, predicate); query work visits only matching facts.
        self._out: dict[tuple[str, str], list[tuple[str, float]]] = defaultdict(list)
        self.fact_count = 0
        for fact in facts:
            confidence = float(fact.confidence)
            if confidence >= 0.3:
                subject = str(fact.subject).strip().lower()
                predicate = str(fact.predicate).strip().lower().replace(" ", "_")
                obj = str(fact.obj).strip().lower()
                self._out[(subject, predicate)].append((obj, confidence))
                self.fact_count += 1
        self.edge_visits = 0

    def infer(self, subject: str, predicate: str, max_hops: int = 4) -> list[dict]:
        pred = predicate.strip().lower().replace(" ", "_")
        if pred not in self.TRANSITIVE_PREDICATES:
            return []
        start = subject.strip().lower()
        visited = {start}
        frontier = [(start, 1.0, [start])]
        derived: dict[str, dict] = {}
        for hop in range(1, max_hops + 1):
            following = []
            for node, confidence, path in frontier:
                for obj, fact_confidence in self._out.get((node, pred), ()):
                    self.edge_visits += 1
                    new_conf = confidence * fact_confidence * self.DECAY_PER_HOP
                    if obj not in derived or new_conf > derived[obj]["confidence"]:
                        derived[obj] = {
                            "object": obj, "confidence": round(new_conf, 3),
                            "hops": hop, "path": path + [obj],
                        }
                    if obj not in visited:
                        visited.add(obj)
                        following.append((obj, new_conf, path + [obj]))
            frontier = following
            if not frontier:
                break
        return sorted(
            [item for item in derived.values() if item["hops"] > 1],
            key=lambda item: item["confidence"], reverse=True,
        )
