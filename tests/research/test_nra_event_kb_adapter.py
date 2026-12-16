from collections import OrderedDict, defaultdict

from backend.knowledge.knowledge_base import Fact, KnowledgeBase
from research.nra_event.kb_adapter import EventIndexedKB


def make_kb(facts):
    # Exercise the real KnowledgeBase.query/infer methods without loading or
    # writing the user's local JSONL persistence file in tests.
    kb = KnowledgeBase.__new__(KnowledgeBase)
    kb._facts = OrderedDict()
    kb._by_subject = defaultdict(set)
    kb._by_predicate = defaultdict(set)
    kb._by_object = defaultdict(set)
    kb._write_buffer = []
    kb._BUFFER_SIZE = 50
    for fact in facts:
        fid = fact.fact_id
        kb._facts[fid] = fact
        kb._by_subject[fact.subject].add(fid)
        kb._by_predicate[fact.predicate].add(fid)
        kb._by_object[fact.obj].add(fid)
    return kb


def test_overlay_matches_real_kb_transitive_inference():
    kb = make_kb([
        Fact("Python", "is_a", "language", 0.99),
        Fact("language", "is_a", "formal_system", 0.95),
        Fact("formal_system", "is_a", "symbolic_system", 0.9),
        Fact("Python", "requires", "syntax", 1.0),
        Fact("language", "is_a", "communication_system", 0.8),
        Fact("noise", "is_a", "irrelevant", 0.99),
        Fact("weak", "is_a", "ignored", 0.2),
    ])
    overlay = EventIndexedKB(kb)
    assert overlay.infer("PYTHON", "is_a") == kb.infer("PYTHON", "is_a")
    assert overlay.infer("python", "requires") == kb.infer("python", "requires") == []
    assert overlay.infer("python", "is_a", max_hops=2) == kb.infer(
        "python", "is_a", max_hops=2
    )


def test_overlay_visits_only_relevant_indexed_facts():
    kb = make_kb([
        Fact("root", "is_a", "branch"),
        Fact("branch", "is_a", "leaf"),
        Fact("unrelated", "is_a", "elsewhere"),
    ])
    overlay = EventIndexedKB(kb)
    assert overlay.infer("root", "is_a") == kb.infer("root", "is_a")
    assert overlay.edge_visits == 2


def test_overlay_observes_confidence_updates_without_copying_facts():
    fact = Fact("a", "is_a", "b", 0.5)
    kb = make_kb([fact])
    overlay = EventIndexedKB(kb)
    # KB.store updates the existing Fact object in place for duplicate IDs.
    kb.store(Fact("a", "is_a", "b", 0.9, source="new-source"))
    assert overlay.kb._facts[fact.fact_id] is fact
    assert overlay.infer("a", "is_a") == kb.infer("a", "is_a")


def test_overlay_matches_cycle_behavior():
    kb = make_kb([Fact("a", "is_a", "b"), Fact("b", "is_a", "a")])
    overlay = EventIndexedKB(kb)
    assert overlay.infer("a", "is_a") == kb.infer("a", "is_a")
    assert overlay.infer("a", "is_a")[0]["object"] == "a"
