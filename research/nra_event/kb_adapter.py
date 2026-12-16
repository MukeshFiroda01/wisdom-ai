"""Composite event index over WISDOM's existing KnowledgeBase.

This is an overlay: it retains references to existing Fact objects and stores
only fact IDs in a (subject, predicate) index. It does not duplicate triples.
"""
from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from backend.knowledge.knowledge_base import KnowledgeBase


class EventIndexedKB:
    """Indexed overlay that delegates fact storage and semantics to WISDOM KB."""

    def __init__(self, kb: "KnowledgeBase"):
        self.kb = kb
        self._by_subject_predicate: dict[tuple[str, str], set[str]] = defaultdict(set)
        for fid, fact in kb._facts.items():
            self._by_subject_predicate[(fact.subject, fact.predicate)].add(fid)
        self.edge_visits = 0

    def on_store(self, fact_id: str) -> None:
        """Call after KB.store for a newly inserted fact."""
        fact = self.kb._facts.get(fact_id)
        if fact is not None:
            self._by_subject_predicate[(fact.subject, fact.predicate)].add(fact_id)

    def on_evict(self, fact_id: str, subject: str, predicate: str) -> None:
        """Call when the underlying KB evicts a fact from RAM."""
        key = (subject.strip().lower(), predicate.strip().lower().replace(" ", "_"))
        ids = self._by_subject_predicate.get(key)
        if ids is not None:
            ids.discard(fact_id)
            if not ids:
                self._by_subject_predicate.pop(key, None)

    def infer(self, subject: str, predicate: str, max_hops: int = 4) -> list[dict]:
        # Preserve the existing KB's query order: candidates are first formed
        # from the subject index, intersected with the predicate index, then
        # sorted by fact confidence. Stable sorting preserves tie behavior.
        p = predicate.strip().lower().replace(" ", "_")
        if p not in self.kb.TRANSITIVE_PREDICATES:
            return []
        s0 = subject.strip().lower()
        visited = {s0}
        frontier = [(s0, 1.0, [s0])]
        derived: dict[str, dict] = {}
        for hop in range(1, max_hops + 1):
            next_frontier = []
            for node, conf, path in frontier:
                candidates = set(self.kb._by_subject.get(node, set()))
                candidates.intersection_update(self.kb._by_predicate.get(p, set()))
                facts = [
                    self.kb._facts[fid]
                    for fid in candidates
                    if fid in self.kb._facts and self.kb._facts[fid].confidence >= 0.3
                ]
                facts.sort(key=lambda fact: fact.confidence, reverse=True)
                for fact in facts:
                    obj = fact.obj
                    new_conf = conf * fact.confidence * self.kb._DECAY_PER_HOP
                    if obj not in derived or new_conf > derived[obj]["confidence"]:
                        derived[obj] = {
                            "object": obj,
                            "confidence": round(new_conf, 3),
                            "hops": hop,
                            "path": path + [obj],
                        }
                    if obj not in visited:
                        visited.add(obj)
                        next_frontier.append((obj, new_conf, path + [obj]))
            frontier = next_frontier
            if not frontier:
                break
        return sorted(
            [d for d in derived.values() if d["hops"] > 1],
            key=lambda d: d["confidence"],
            reverse=True,
        )
