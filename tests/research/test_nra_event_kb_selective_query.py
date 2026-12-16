from research.nra_event.benchmark_kb_selective_query import (
    make_kb,
    run_case,
    selective_query,
)


def fact_order(facts):
    return [fact.fact_id for fact in facts]


def test_selective_query_matches_kb_for_skewed_three_index_query():
    kb = make_kb(240, seed=17)
    query = {"predicate": "common_relation", "obj": "object_1"}
    baseline = kb.query(**query)
    candidate = selective_query(kb, **query)
    assert fact_order(candidate) == fact_order(baseline)
    assert len(candidate) == 1


def test_selective_query_matches_kb_without_ties_across_sizes():
    for size in (100, 500, 1500):
        result = run_case(size, repeats=2, seed=size)
        assert result["exact_fact_order_equivalence"] is True
        assert result["result_count"] == 1
        assert result["selective_candidate_index_size"] == 1
        assert result["baseline_candidate_index_size"] > 1


def test_selective_query_preserves_tied_confidence_order_and_lru_effects():
    baseline_kb = make_kb(300, seed=29)
    candidate_kb = make_kb(300, seed=29)
    for fact in baseline_kb._facts.values():
        fact.confidence = 0.75
    for fact in candidate_kb._facts.values():
        fact.confidence = 0.75

    queries = [
        {"subject": "entity_0"},
        {"predicate": "common_relation"},
        {"obj": "object_1"},
        {"subject": "entity_1", "predicate": "common_relation"},
        {"predicate": "common_relation", "obj": "object_1"},
        {"subject": "missing", "predicate": "common_relation"},
        {"subject": "entity_2", "predicate": "rare_relation", "obj": "object_2"},
        {},
    ]
    for query in queries:
        expected = baseline_kb.query(**query)
        actual = selective_query(candidate_kb, **query)
        assert fact_order(actual) == fact_order(expected)
        assert list(candidate_kb._facts) == list(baseline_kb._facts)


def test_selective_query_matches_randomized_constraint_combinations():
    for seed in range(5):
        baseline_kb = make_kb(500, seed=seed)
        candidate_kb = make_kb(500, seed=seed)
        queries = [
            {"subject": f"entity_{i}"} for i in (0, 1, 7, 49, 99)
        ] + [
            {"predicate": p} for p in ("common_relation", "rare_relation", "absent")
        ] + [
            {"obj": f"object_{i}"} for i in (0, 1, 99, 499, 700)
        ]
        for query in queries:
            expected = baseline_kb.query(**query)
            actual = selective_query(candidate_kb, **query)
            assert fact_order(actual) == fact_order(expected)
            assert list(candidate_kb._facts) == list(baseline_kb._facts)
