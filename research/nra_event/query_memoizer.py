"""Research-only exact-result memoization for repeated KnowledgeBase queries.

The cache preserves the current query implementation's result ordering and
LRU touches for qualifying facts. Callers must route writes through store()
or call clear() after any external mutation.
"""
from __future__ import annotations

from collections import OrderedDict
from typing import Optional

from backend.knowledge.knowledge_base import Fact, KnowledgeBase


class QueryMemoizer:
    """Bounded memoization layer for repeated, unchanged KB queries."""

    def __init__(self, kb: KnowledgeBase, max_entries: int = 256):
        if max_entries < 1:
            raise ValueError("max_entries must be positive")
        self.kb = kb
        self.max_entries = max_entries
        self._cache: OrderedDict[
            tuple[Optional[str], Optional[str], Optional[str], float],
            tuple[tuple[str, ...], tuple[str, ...]],
        ] = OrderedDict()
        self.hits = 0
        self.misses = 0

    @staticmethod
    def _key(subject, predicate, obj, min_confidence):
        s = subject.strip().lower() if subject else None
        p = predicate.strip().lower() if predicate else None
        o = obj.strip().lower() if obj else None
        return s, p, o, float(min_confidence)

    def clear(self) -> None:
        self._cache.clear()

    def store(self, fact: Fact) -> str:
        """Write through and invalidate all query entries."""
        result = self.kb.store(fact)
        self.clear()
        return result

    def query(
        self,
        subject: Optional[str] = None,
        predicate: Optional[str] = None,
        obj: Optional[str] = None,
        min_confidence: float = 0.3,
    ) -> list[Fact]:
        key = self._key(subject, predicate, obj, min_confidence)

        # The unfiltered baseline builds its candidate set from _facts.keys().
        # That iteration order depends on the current LRU order, so replaying a
        # prior result would not preserve stable tie ordering after intervening
        # accesses. Keep this query on the exact baseline path.
        if key[:3] == (None, None, None):
            self.misses += 1
            return self.kb.query(
                subject=subject,
                predicate=predicate,
                obj=obj,
                min_confidence=min_confidence,
            )

        cached = self._cache.get(key)
        if cached is not None:
            touch_ids, result_ids = cached
            # A fact may have been evicted through direct KB access. Never
            # resurrect it or return a stale partial result.
            if all(fid in self.kb._facts for fid in touch_ids):
                for fid in touch_ids:
                    self.kb._facts.move_to_end(fid)
                results = [self.kb._facts[fid] for fid in result_ids]
                self._cache.move_to_end(key)
                self.hits += 1
                return results
            del self._cache[key]

        self.misses += 1
        s, p, o, threshold = key
        candidates = None
        if s is not None:
            s_set = self.kb._by_subject.get(s, set())
            candidates = set(s_set) if candidates is None else candidates & s_set
        if p is not None:
            p_set = self.kb._by_predicate.get(p, set())
            candidates = set(p_set) if candidates is None else candidates & p_set
        if o is not None:
            o_set = self.kb._by_object.get(o, set())
            candidates = set(o_set) if candidates is None else candidates & o_set
        if candidates is None:
            candidates = set(self.kb._facts.keys())

        results = []
        touch_ids = []
        for fid in candidates:
            fact = self.kb._facts.get(fid)
            if fact and fact.confidence >= threshold:
                self.kb._facts.move_to_end(fid)
                touch_ids.append(fid)
                results.append(fact)
        results.sort(key=lambda fact: fact.confidence, reverse=True)
        result_ids = tuple(fact.fact_id for fact in results)
        self._cache[key] = (tuple(touch_ids), result_ids)
        self._cache.move_to_end(key)
        while len(self._cache) > self.max_entries:
            self._cache.popitem(last=False)
        return results

    def stats(self) -> dict[str, int]:
        return {
            "entries": len(self._cache),
            "hits": self.hits,
            "misses": self.misses,
            "max_entries": self.max_entries,
        }
