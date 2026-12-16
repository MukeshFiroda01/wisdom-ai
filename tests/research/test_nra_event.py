from research.nra_event.benchmark import DenseReference, EventGraph, make_cases

def test_sparse_and_dense_predictions_match():
    mapping, query, expected = make_cases(64, 6, 3)
    sparse, dense = EventGraph(64, 3), DenseReference(64)
    for src, targets in mapping.items():
        sparse.learn([src], targets)
        dense.learn([src], targets)
    assert sparse.predict(query) == dense.predict(query) == expected

def test_event_graph_visits_only_reachable_edges():
    graph = EventGraph(1000, 4)
    graph.learn([1], [10, 11, 12, 13])
    graph.learn([900], [20, 21, 22, 23])
    assert graph.predict([1]) == {10, 11, 12, 13}
    assert graph.edge_visits == 4
    assert graph.edge_count == 8

def test_empty_input():
    assert EventGraph(10).predict([]) == set()
    assert DenseReference(10).predict([]) == set()
