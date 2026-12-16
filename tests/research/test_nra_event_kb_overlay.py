from research.nra_event.benchmark_kb_overlay import make_facts, make_kb
from research.nra_event.kb_adapter import EventIndexedKB


def test_event_overlay_matches_kb_inference_at_multiple_graph_sizes():
    for size in (100, 500, 1500):
        kb = make_kb(make_facts(size, seed=size))
        overlay = EventIndexedKB(kb)
        for subject in ("root", "node_0", "noise_subject_50"):
            assert overlay.infer(subject, "is_a", max_hops=4) == kb.infer(
                subject, "is_a", max_hops=4
            )


def test_overlay_updates_and_evictions_can_be_synchronized():
    from backend.knowledge.knowledge_base import Fact

    first = Fact("root", "is_a", "branch")
    second = Fact("branch", "is_a", "leaf")
    kb = make_kb([first])
    overlay = EventIndexedKB(kb)
    kb.store(second)
    overlay.on_store(second.fact_id)
    assert overlay.infer("root", "is_a") == kb.infer("root", "is_a")

    kb._facts.pop(first.fact_id)
    kb._by_subject[first.subject].discard(first.fact_id)
    kb._by_predicate[first.predicate].discard(first.fact_id)
    kb._by_object[first.obj].discard(first.fact_id)
    overlay.on_evict(first.fact_id, first.subject, first.predicate)
    assert overlay.infer("root", "is_a") == kb.infer("root", "is_a")
