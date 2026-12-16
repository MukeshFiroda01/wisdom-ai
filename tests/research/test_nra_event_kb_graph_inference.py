from research.nra_event.benchmark_kb_graph_inference import (
    adjacency_infer,
    build_adjacency,
    build_compact_adjacency,
    compact_adjacency_infer,
    make_graph_kb,
    run_case,
    run_compact_case,
)


def test_adjacency_inference_matches_kb_infer_across_graph_shapes():
    for nodes, degree in ((24, 2), (40, 5), (64, 8)):
        kb = make_graph_kb(nodes, degree)
        adjacency = build_adjacency(kb)
        for root in ("node_0", "node_3", f"node_{nodes - 1}"):
            assert adjacency_infer(adjacency, root, 4) == kb.infer(root, "is_a", 4)


def test_adjacency_inference_preserves_empty_and_unknown_roots():
    kb = make_graph_kb(20, 2)
    adjacency = build_adjacency(kb)
    assert adjacency_infer(adjacency, "unknown", 4) == []
    assert adjacency_infer(adjacency, "node_0", 0) == []


def test_graph_inference_benchmark_checks_exact_equivalence_and_amortization():
    result = run_case(nodes=48, degree=3, query_count=4, repeats=2)
    assert result["exact_output_equivalence"] is True
    assert result["adjacency_fact_references"] == 48 * 3
    assert result["build_ms"] >= 0
    assert result["adjacency_build_plus_query_ms"] >= result["adjacency_query_batch_ms"]



def test_adjacency_inference_does_not_resurrect_evicted_facts():
    baseline = make_graph_kb(32, 4)
    candidate = make_graph_kb(32, 4)
    initial_order = list(candidate._facts)
    adjacency = build_adjacency(candidate)
    from collections import OrderedDict
    candidate._facts = OrderedDict(
        (fid, candidate._facts[fid]) for fid in initial_order
    )

    baseline._evict_lru()
    candidate._evict_lru()

    expected = baseline.infer("node_0", "is_a", 4)
    actual = adjacency_infer(adjacency, "node_0", 4, kb=candidate)
    assert actual == expected





def test_compact_adjacency_matches_kb_infer_and_reports_compact_payload():
    kb = make_graph_kb(64, 4)
    compact = build_compact_adjacency(kb)
    for root in ("node_0", "node_7", "node_63"):
        assert compact_adjacency_infer(compact, root, 4) == kb.infer(root, "is_a", 4)

    result = run_compact_case(nodes=48, degree=3, query_count=4, repeats=2)
    assert result["exact_output_equivalence"] is True
    assert result["numeric_array_payload_bytes"] > 0
    assert result["edges"] == 48 * 3
    assert result["compact_build_plus_query_ms"] >= result["compact_query_batch_ms"]

def test_compact_cache_build_preserves_lru_and_skips_evicted_facts():
    baseline = make_graph_kb(64, 4)
    candidate = make_graph_kb(64, 4)
    initial_order = list(candidate._facts)
    compact = build_compact_adjacency(candidate)
    assert list(candidate._facts) == initial_order

    baseline._evict_lru()
    candidate._evict_lru()
    expected = baseline.infer("node_0", "is_a", 4)
    actual = compact_adjacency_infer(compact, "node_0", 4, kb=candidate)
    assert actual == expected

