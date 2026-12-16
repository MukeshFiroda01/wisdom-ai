"""Data-driven relation-composition rule induction for NRA research.

Rules are induced only from observed graph examples. No relation names or
composition rules are built into the learner.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Iterable

Triple = tuple[str, str, str]


@dataclass(frozen=True)
class CompositionRule:
    first_relation: str
    second_relation: str
    predicted_relation: str
    support: int
    confidence: float


class RelationCompositionLearner:
    """Learn relation-pair -> relation rules from observed length-two paths."""

    def __init__(self, min_support: int = 2, min_confidence: float = 0.8) -> None:
        if min_support < 1:
            raise ValueError("min_support must be >= 1")
        if not 0.0 <= min_confidence <= 1.0:
            raise ValueError("min_confidence must be between 0 and 1")
        self.min_support = min_support
        self.min_confidence = min_confidence
        self.rules: dict[tuple[str, str], CompositionRule] = {}

    def fit(self, facts: Iterable[Triple]) -> "RelationCompositionLearner":
        facts = set(facts)
        outgoing: dict[str, list[tuple[str, str]]] = defaultdict(list)
        direct: dict[tuple[str, str], set[str]] = defaultdict(set)
        for subject, relation, obj in facts:
            outgoing[subject].append((relation, obj))
            direct[(subject, obj)].add(relation)

        totals: Counter[tuple[str, str]] = Counter()
        outcomes: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
        for subject, first_edges in outgoing.items():
            for first_relation, middle in first_edges:
                for second_relation, target in outgoing.get(middle, ()):
                    key = (first_relation, second_relation)
                    totals[key] += 1
                    for target_relation in direct.get((subject, target), ()):
                        outcomes[key][target_relation] += 1

        learned: dict[tuple[str, str], CompositionRule] = {}
        for key, counts in outcomes.items():
            relation, support = counts.most_common(1)[0]
            confidence = support / totals[key]
            if support >= self.min_support and confidence >= self.min_confidence:
                learned[key] = CompositionRule(
                    key[0], key[1], relation, support, confidence
                )
        self.rules = learned
        return self

    def predict(self, first_relation: str, second_relation: str) -> CompositionRule | None:
        return self.rules.get((first_relation, second_relation))

    def predict_triple(
        self,
        first_edge: tuple[str, str, str],
        second_edge: tuple[str, str, str],
    ) -> Triple | None:
        """Predict the composed endpoint relation for a connected two-edge path."""
        subject, first_relation, middle = first_edge
        middle_subject, second_relation, target = second_edge
        if middle != middle_subject:
            return None
        rule = self.predict(first_relation, second_relation)
        if rule is None:
            return None
        return (subject, rule.predicted_relation, target)
