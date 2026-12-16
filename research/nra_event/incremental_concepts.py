"""Incremental evidence index for WISDOM property generalization.

Research-only: candidate generation mirrors ConceptFormation._generalize_properties.
No ontology mutation, persistence, or production hooks are performed here.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Iterable, Mapping


@dataclass(frozen=True)
class PropertyCandidate:
    category: str
    property_name: str
    property_value: str
    confidence: float
    instance_count: int
    evidence: tuple[str, ...]


class IncrementalConceptIndex:
    def __init__(
        self,
        facts: Iterable[Any] = (),
        min_instances: int = 5,
        min_confidence: float = 0.70,
        min_coverage: float = 0.60,
    ):
        self.min_instances = min_instances
        self.min_confidence = min_confidence
        self.min_coverage = min_coverage
        self._facts: dict[str, Any] = {}
        self._by_subject: dict[str, dict[str, Any]] = defaultdict(dict)
        self._categories_by_subject: dict[str, set[str]] = defaultdict(set)
        self._members_by_category: dict[str, set[str]] = defaultdict(set)
        self._supporters: dict[tuple[str, str, str], dict[str, float]] = defaultdict(dict)
        self.fact_updates = 0
        for fact in facts:
            self.upsert(fact)

    def upsert(self, fact: Any) -> set[str]:
        """Insert/replace a fact after KB.store; return affected categories."""
        fid = fact.fact_id
        old = self._facts.get(fid)
        affected = self._remove_indexed(old) if old is not None else set()
        self._facts[fid] = fact
        self._by_subject[fact.subject][fid] = fact
        subject = fact.subject
        if fact.predicate == "is_a":
            category = fact.obj
            self._categories_by_subject[subject].add(category)
            self._members_by_category[category].add(subject)
            affected.add(category)
            # Property evidence can precede the membership event.
            for prior in self._by_subject[subject].values():
                if prior.predicate != "is_a" and prior.confidence >= 0.5:
                    self._supporters[(category, prior.predicate, prior.obj)][subject] = prior.confidence
        elif fact.confidence >= 0.5:
            for category in self._categories_by_subject.get(subject, ()):
                self._supporters[(category, fact.predicate, fact.obj)][subject] = fact.confidence
                affected.add(category)
        self.fact_updates += 1
        return affected

    def remove(self, fact_id: str) -> set[str]:
        fact = self._facts.pop(fact_id, None)
        if fact is None:
            return set()
        affected = self._remove_indexed(fact)
        self._by_subject.get(fact.subject, {}).pop(fact_id, None)
        return affected

    def _remove_indexed(self, fact: Any) -> set[str]:
        affected: set[str] = set()
        subject = fact.subject
        if fact.predicate == "is_a":
            category = fact.obj
            self._categories_by_subject.get(subject, set()).discard(category)
            members = self._members_by_category.get(category)
            if members is not None:
                members.discard(subject)
                if not members:
                    self._members_by_category.pop(category, None)
            for key in list(self._supporters):
                if key[0] == category:
                    self._supporters[key].pop(subject, None)
                    affected.add(category)
                    if not self._supporters[key]:
                        self._supporters.pop(key, None)
        elif fact.confidence >= 0.5:
            for category in self._categories_by_subject.get(subject, ()):
                self._supporters[(category, fact.predicate, fact.obj)].pop(subject, None)
                affected.add(category)
        return affected

    def candidates(
        self,
        ontology_categories: Iterable[str],
        existing_properties: Mapping[str, set[str]] | None = None,
    ) -> list[PropertyCandidate]:
        allowed = set(ontology_categories)
        existing_properties = existing_properties or {}
        out: list[PropertyCandidate] = []
        for (category, predicate, value), supporters in self._supporters.items():
            if category not in allowed or predicate in existing_properties.get(category, set()):
                continue
            members = self._members_by_category.get(category, set())
            if len(members) < self.min_instances:
                continue
            coverage = len(supporters) / len(members)
            if coverage < self.min_coverage:
                continue
            avg = sum(supporters.values()) / len(supporters)
            if avg < self.min_confidence:
                continue
            out.append(PropertyCandidate(
                category, predicate, value, round(avg * coverage, 4),
                len(supporters), tuple(list(supporters)[:5])
            ))
        return sorted(out, key=lambda c: (c.category, c.property_name, c.property_value))
