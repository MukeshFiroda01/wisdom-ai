"""Correctness-preserving adapter for WISDOM's KnowledgeBase inference.

WISDOM already uses subject and predicate inverted indexes and stable confidence
sorting. This adapter deliberately delegates inference to that implementation:
a second composite index has not yet shown a safe performance advantage.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from backend.knowledge.knowledge_base import KnowledgeBase


class EventIndexedKB:
    """Experimental adapter retained as a benchmark control, not an optimizer."""

    def __init__(self, kb: "KnowledgeBase"):
        self.kb = kb
        self.edge_visits = 0

    def on_store(self, fact_id: str) -> None:
        """No-op: inference reads the authoritative KB indexes directly."""

    def on_evict(self, fact_id: str, subject: str, predicate: str) -> None:
        """No-op: inference reads the authoritative KB indexes directly."""

    def infer(self, subject: str, predicate: str, max_hops: int = 4) -> list[dict]:
        """Preserve exact WISDOM behavior, including LRU and tie ordering."""
        return self.kb.infer(subject, predicate, max_hops=max_hops)
