from research.nra_event.benchmark_kb_graph_inference import make_graph_kb
from research.nra_event.confidence_pruning import (
    filter_full_results,
    infer_thresholded,
)


def test_thresholded_inference_matches_filtered_full_inference():
    for nodes, degree in ((32, 2), (64, 4), (128, 8)):
        for threshold in (0.1, 0.2, 0.35, 0.5, 0.7):
            kb = make_graph_kb(nodes, degree)
            expected = filter_full_results(kb.infer("node_0", "is_a"), threshold)
            actual, _ = infer_thresholded(kb, "node_0", "is_a", threshold)
            assert actual == expected


def test_thresholded_inference_reports_less_work_for_high_threshold():
    kb = make_graph_kb(128, 8)
    full = kb.infer("node_0", "is_a")
    actual, stats = infer_thresholded(kb, "node_0", "is_a", 0.75)
    assert actual == filter_full_results(full, 0.75)
    assert stats["expanded_nodes"] < 1 + 8 + 64 + 128


def test_thresholded_inference_handles_non_transitive_predicate():
    kb = make_graph_kb(32, 2)
    result, stats = infer_thresholded(kb, "node_0", "causes", 0.5)
    assert result == []
    assert stats == {"expanded_nodes": 0, "queried_facts": 0, "pruned_paths": 0}


def test_thresholded_inference_validates_arguments():
    import pytest

    kb = make_graph_kb(16, 2)
    with pytest.raises(ValueError):
        infer_thresholded(kb, "node_0", "is_a", 1.1)
    with pytest.raises(ValueError):
        infer_thresholded(kb, "node_0", "is_a", 0.5, max_hops=0)
