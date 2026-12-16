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


def test_adapter_preserves_real_kb_transitive_inference():
    kb = make_kb([
        Fact("Python", "is_a", "language", 0.99),
        Fact("language", "is_a", "formal_system", 0.95),
        Fact("formal_system", "is_a", "symbolic_system", 0.9),
        Fact("Python", "requires", "syntax", 1.0),
        Fact("language", "is_a", "communication_system", 0.8),
        Fact("noise", "is_a", "irrelevant", 0.99),
        Fact("weak", "is_a", "ignored", 0.2),
    ])
    adapter = EventIndexedKB(kb)
    assert adapter.infer("PYTHON", "is_a") == kb.infer("PYTHON", "is_a")
    assert adapter.infer("python", "requires") == kb.infer("python", "requires") == []
    assert adapter.infer("python", "is_a", max_hops=2) == kb.infer(
        "python", "is_a", max_hops=2
    )


def test_adapter_observes_kb_updates_and_evictions_without_duplicate_state():
    first = Fact("root", "is_a", "branch")
    second = Fact("branch", "is_a", "leaf")
    kb = make_kb([first])
    adapter = EventIndexedKB(kb)

    kb.store(second)
    adapter.on_store(second.fact_id)
    assert adapter.infer("root", "is_a") == kb.infer("root", "is_a")

    kb._facts.pop(first.fact_id)
    kb._by_subject[first.subject].discard(first.fact_id)
    kb._by_predicate[first.predicate].discard(first.fact_id)
    kb._by_object[first.obj].discard(first.fact_id)
    adapter.on_evict(first.fact_id, first.subject, first.predicate)
    assert adapter.infer("root", "is_a") == kb.infer("root", "is_a")


def test_adapter_preserves_cycle_behavior():
    kb = make_kb([Fact("a", "is_a", "b"), Fact("b", "is_a", "a")])
    adapter = EventIndexedKB(kb)
    assert adapter.infer("a", "is_a") == kb.infer("a", "is_a")
    assert adapter.infer("a", "is_a")[0]["object"] == "a"
