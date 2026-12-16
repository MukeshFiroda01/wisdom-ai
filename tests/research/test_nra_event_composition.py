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
