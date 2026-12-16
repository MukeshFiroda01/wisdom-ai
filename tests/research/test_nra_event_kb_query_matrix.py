from research.nra_event.benchmark_kb_query_matrix import query_cases, run_case


def test_query_matrix_preserves_exact_results_for_all_query_shapes():
    rows = run_case(total=600, repeats=2, seed=41)
    assert len(rows) == len(query_cases(600))
    assert all(row["exact_fact_order_equivalence"] for row in rows)
    assert {row["case"] for row in rows} >= {
        "subject_only",
        "predicate_only_common",
        "predicate_only_rare",
        "object_only",
        "subject_predicate",
        "subject_object",
        "predicate_object",
        "three_way",
        "empty_intersection",
        "missing_key",
    }


def test_query_matrix_reports_candidate_sizes_and_empty_results():
    rows = {row["case"]: row for row in run_case(total=600, repeats=2, seed=42)}
    assert rows["predicate_object"]["smallest_index_size"] == 1
    assert rows["empty_intersection"]["result_count"] == 0
    assert rows["missing_key"]["result_count"] == 0
