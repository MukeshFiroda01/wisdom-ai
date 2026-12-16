from collections import OrderedDict, defaultdict

from backend.knowledge.knowledge_base import Fact, KnowledgeBase
from research.nra_event.query_memoizer import QueryMemoizer


def make_kb():
    kb = KnowledgeBase.__new__(KnowledgeBase)
    kb._facts = OrderedDict()
    kb._by_subject = defaultdict(set)
    kb._by_predicate = defaultdict(set)
    kb._by_object = defaultdict(set)
    kb._write_buffer = []
    kb._BUFFER_SIZE = 50
    for i in range(500):
        fact = Fact(
            f"entity_{i % 50}",
            "common_relation" if i % 10 else "rare_relation",
            f"object_{i % 80}",
            0.5 if i % 3 else 0.9,
        )
        kb._facts[fact.fact_id] = fact
        kb._by_subject[fact.subject].add(fact.fact_id)
        kb._by_predicate[fact.predicate].add(fact.fact_id)
        kb._by_object[fact.obj].add(fact.fact_id)
    return kb


def ids(facts):
    return [fact.fact_id for fact in facts]


def test_memoized_query_matches_results_and_lru_order_on_cache_hit():
    baseline = make_kb()
    candidate = make_kb()
    memo = QueryMemoizer(candidate)
    query = {"predicate": "common_relation", "obj": "object_1"}

    assert ids(memo.query(**query)) == ids(baseline.query(**query))
    assert ids(memo.query(**query)) == ids(baseline.query(**query))
    assert list(candidate._facts) == list(baseline._facts)
    assert memo.stats()["hits"] == 1


def test_memoizer_handles_ties_and_confidence_thresholds():
    baseline = make_kb()
    candidate = make_kb()
    memo = QueryMemoizer(candidate)
    for query in (
        {"predicate": "common_relation"},
        {"subject": "entity_4", "min_confidence": 0.8},
        {"predicate": "rare_relation", "obj": "object_7"},
        {"subject": "missing"},
        {},
    ):
        assert ids(memo.query(**query)) == ids(baseline.query(**query))
        assert ids(memo.query(**query)) == ids(baseline.query(**query))
        assert list(candidate._facts) == list(baseline._facts)


def test_write_through_invalidates_cache_and_observes_new_fact():
    kb = make_kb()
    memo = QueryMemoizer(kb)
    query = {"subject": "new_subject"}
    assert memo.query(**query) == []
    memo.store(Fact("new_subject", "new_relation", "new_object", 0.99))
    result = memo.query(**query)
    assert len(result) == 1
    assert result[0].obj == "new_object"
    assert memo.stats()["hits"] == 0


def test_evicted_cached_result_is_never_resurrected():
    kb = make_kb()
    memo = QueryMemoizer(kb)
    query = {"subject": "entity_1"}
    first = memo.query(**query)
    assert first
    for _ in range(500):
        kb._evict_lru()
    result = memo.query(**query)
    assert all(fact.fact_id in kb._facts for fact in result)
    assert memo.stats()["misses"] == 2


def test_cache_is_bounded_and_clearable():
    memo = QueryMemoizer(make_kb(), max_entries=2)
    memo.query(subject="entity_1")
    memo.query(subject="entity_2")
    memo.query(subject="entity_3")
    assert memo.stats()["entries"] == 2
    memo.clear()
    assert memo.stats()["entries"] == 0
