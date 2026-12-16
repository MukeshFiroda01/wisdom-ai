from research.nra_event.composition import DenseRelationalMemory, SparseRelationalMemory

def test_composes_two_edges_without_direct_shortcut():
    sparse, dense = SparseRelationalMemory(8), DenseRelationalMemory(8)
    for model in (sparse, dense):
        model.learn(0, 1)
        model.learn(1, 2)
    assert 2 not in sparse.edges[0]
    assert 2 in sparse.infer(0, max_depth=2)
    assert sparse.infer(0, max_depth=2) == dense.infer(0, max_depth=2)

def test_depth_limit_is_respected():
    graph = SparseRelationalMemory(8)
    graph.learn(0, 1)
    graph.learn(1, 2)
    graph.learn(2, 3)
    assert graph.infer(0, max_depth=2) == {1, 2}
    assert graph.infer(0, max_depth=3) == {1, 2, 3}

def test_unconnected_query_does_not_invent_path():
    graph = SparseRelationalMemory(8)
    graph.learn(0, 1)
    graph.learn(2, 3)
    assert graph.infer(0, max_depth=3) == {1}

from research.nra_event.composition import build_graph, make_queries


def test_query_set_is_balanced_and_excludes_direct_edges():
    n, depth = 64, 3
    edges = build_graph(n, 3, 41)
    queries = make_queries(edges, n, 40, depth, 41)
    assert sum(label for _, _, label in queries) == 20
    assert len(queries) == 40
    assert all((source, target) not in edges for source, target, _ in queries)
