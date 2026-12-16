from dataclasses import dataclass

from research.nra_event.kb_adapter import EventIndexedKB


@dataclass
class Fact:
    subject: str
    predicate: str
    obj: str
    confidence: float = 1.0


class ReferenceKB:
    """Minimal reference matching KnowledgeBase.infer's public semantics."""
    TRANSITIVE_PREDICATES = {"is_a", "part_of", "located_in", "type_of", "subclass_of"}
    _DECAY_PER_HOP = 0.9

    def __init__(self, facts):
        self.facts = list(facts)
        self.edge_visits = 0

    def query(self, subject=None, predicate=None, obj=None, min_confidence=0.3):
        return [f for f in self.facts if
                (subject is None or f.subject == subject) and
                (predicate is None or f.predicate == predicate) and
                (obj is None or f.obj == obj) and f.confidence >= min_confidence]

    def infer(self, subject, predicate, max_hops=4):
        p = predicate.strip().lower().replace(" ", "_")
        if p not in self.TRANSITIVE_PREDICATES:
            return []
        start = subject.strip().lower()
        visited, frontier, derived = {start}, [(start, 1.0, [start])], {}
        for hop in range(1, max_hops + 1):
            following = []
            for node, confidence, path in frontier:
                for fact in self.query(subject=node, predicate=p, min_confidence=0.3):
                    self.edge_visits += 1
                    obj = fact.obj
                    new_conf = confidence * fact.confidence * self._DECAY_PER_HOP
                    if obj not in derived or new_conf > derived[obj]["confidence"]:
                        derived[obj] = {"object": obj, "confidence": round(new_conf, 3),
                                        "hops": hop, "path": path + [obj]}
                    if obj not in visited:
                        visited.add(obj)
                        following.append((obj, new_conf, path + [obj]))
            frontier = following
            if not frontier:
                break
        return sorted([d for d in derived.values() if d["hops"] > 1],
                      key=lambda d: d["confidence"], reverse=True)


def test_event_indexed_kb_matches_reference_transitive_inference():
    facts = [
        Fact("python", "is_a", "language", 0.99),
        Fact("language", "is_a", "formal_system", 0.95),
        Fact("formal_system", "is_a", "symbolic_system", 0.9),
        Fact("python", "requires", "syntax", 1.0),
        Fact("language", "is_a", "communication_system", 0.8),
        Fact("noise", "is_a", "irrelevant", 0.99),
        Fact("weak", "is_a", "ignored", 0.2),
    ]
    reference = ReferenceKB(facts)
    event = EventIndexedKB(facts)
    assert event.infer("python", "is_a") == reference.infer("python", "is_a")
    assert event.infer("python", "requires") == []
    assert event.infer("python", "is_a", max_hops=2) == reference.infer(
        "python", "is_a", max_hops=2
    )


def test_event_index_only_visits_reachable_matching_predicate_edges():
    facts = [Fact("root", "is_a", "branch"), Fact("branch", "is_a", "leaf"),
             Fact("unrelated", "is_a", "elsewhere")]
    event = EventIndexedKB(facts)
    assert event.infer("root", "is_a") == [
        {"object": "leaf", "confidence": 0.81, "hops": 2,
         "path": ["root", "branch", "leaf"]}
    ]
    assert event.edge_visits == 2


def test_cycles_match_reference_and_terminate():
    facts = [Fact("a", "is_a", "b"), Fact("b", "is_a", "a")]
    event = EventIndexedKB(facts)
    reference = ReferenceKB(facts)
    assert event.infer("a", "is_a") == reference.infer("a", "is_a")
    assert event.infer("a", "is_a")[0]["object"] == "a"
