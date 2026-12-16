from research.nra_event.benchmark_kb_selective_query import (
    make_kb,
    run_case,
    selective_query,
)


def test_selective_query_matches_kb_for_skewed_three_index_query():
    kb = make_kb(240, seed=17)
    query = {"predicate": "common_relation", "obj": "object_1"}
    baseline = kb.query(**query)
    candidate = selective_query(kb, **query)
    assert [fact.fact_id for fact in candidate] == [fact.fact_id for fact in baseline]
    assert len(candidate) == 1


def test_selective_query_matches_kb_without_ties_across_sizes():
    for size in (100, 500, 1500):
        result = run_case(size, repeats=2, seed=size)
        assert result["exact_fact_order_equivalence"] is True
        assert result["result_count"] == 1
        assert result["selective_candidate_index_size"] == 1
        assert result["baseline_candidate_index_size"] > 1
