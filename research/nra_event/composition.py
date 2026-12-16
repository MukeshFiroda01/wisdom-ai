"""Compositional generalization: infer multi-hop relations from learned edges.

The query pairs are never stored as direct edges. Sparse BFS traverses only
outgoing edges from reached nodes; the dense reference scans every possible
destination for each expanded node. This isolates graph composition, not
general intelligence.
"""
from __future__ import annotations
import argparse, json, random, statistics, time, tracemalloc
from collections import defaultdict, deque
from dataclasses import dataclass

class SparseRelationalMemory:
    def __init__(self, n: int):
        self.n = n
        self.edges: dict[int, set[int]] = defaultdict(set)
        self.edge_visits = 0

    def learn(self, source: int, target: int) -> None:
        self.edges[source].add(target)

    def infer(self, source: int, max_depth: int = 3) -> set[int]:
        reached, frontier = {source}, deque([(source, 0)])
        while frontier:
            node, depth = frontier.popleft()
            if depth == max_depth:
                continue
            for nxt in self.edges.get(node, ()):
                self.edge_visits += 1
                if nxt not in reached:
                    reached.add(nxt)
                    frontier.append((nxt, depth + 1))
        reached.discard(source)
        return reached

class DenseRelationalMemory:
    def __init__(self, n: int):
        self.n = n
        self.matrix = [[False] * n for _ in range(n)]
        self.scan_terms = 0

    def learn(self, source: int, target: int) -> None:
        self.matrix[source][target] = True

    def infer(self, source: int, max_depth: int = 3) -> set[int]:
        reached, frontier = {source}, {source}
        for _ in range(max_depth):
            next_frontier = set()
            for node in frontier:
                for target in range(self.n):
                    self.scan_terms += 1
                    if self.matrix[node][target] and target not in reached:
                        reached.add(target)
                        next_frontier.add(target)
            frontier = next_frontier
            if not frontier:
                break
        reached.discard(source)
        return reached

@dataclass
class Result:
    nodes: int
    learned_edges: int
    query_count: int
    sparse_ms: float
    dense_ms: float
    sparse_peak_kib: float
    dense_peak_kib: float
    sparse_edge_visits: int
    dense_scan_terms: int
    exact_query_accuracy: float
    novel_composition_rate: float

def build_graph(n: int, degree: int, seed: int):
    rng = random.Random(seed)
    edges = set()
    for source in range(n):
        choices = [x for x in range(n) if x != source]
        for target in rng.sample(choices, min(degree, len(choices))):
            edges.add((source, target))
    return edges

def make_queries(edges, n: int, count: int, seed: int):
    rng = random.Random(seed + 1)
    adjacency = defaultdict(set)
    for a, b in edges:
        adjacency[a].add(b)
    queries, attempts = [], 0
    while len(queries) < count and attempts < count * 100:
        attempts += 1
        source = rng.randrange(n)
        first = list(adjacency[source])
        if not first:
            continue
        mid = rng.choice(first)
        second = list(adjacency[mid])
        if not second:
            continue
        target = rng.choice(second)
        if target == source or (source, target) in edges:
            continue
        queries.append((source, target))
    return queries

def run_case(n: int, degree: int, query_count: int, depth: int, seed: int):
    edges = build_graph(n, degree, seed)
    queries = make_queries(edges, n, query_count, seed)
    sparse, dense = SparseRelationalMemory(n), DenseRelationalMemory(n)
    for a, b in edges:
        sparse.learn(a, b)
        dense.learn(a, b)
    expected = []
    for source, target in queries:
        expected.append(target in sparse.infer(source, depth))
    # Reset counters so measurement includes exactly one timed pass.
    sparse.edge_visits = dense.scan_terms = 0
    def timed(model, counter_name):
        tracemalloc.start()
        start = time.perf_counter()
        answers = [target in model.infer(source, depth) for source, target in queries]
        elapsed = (time.perf_counter() - start) * 1000
        peak = tracemalloc.get_traced_memory()[1] / 1024
        tracemalloc.stop()
        return answers, elapsed, peak
    sa, st, sm = timed(sparse, "edge_visits")
    da, dt, dm = timed(dense, "scan_terms")
    if sa != da or sa != expected:
        raise AssertionError("Sparse and dense graph inference disagree.")
    positives = sum(expected)
    return Result(n, len(edges), len(queries), st, dt, sm, dm,
                  sparse.edge_visits, dense.scan_terms,
                  sum(a == b for a, b in zip(sa, expected)) / max(1, len(expected)),
                  positives / max(1, len(expected))).__dict__

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sizes", nargs="+", type=int, default=[128, 256, 512])
    p.add_argument("--degree", type=int, default=3)
    p.add_argument("--queries", type=int, default=100)
    p.add_argument("--depth", type=int, default=3)
    p.add_argument("--seed", type=int, default=41)
    a = p.parse_args()
    print(json.dumps([run_case(n, min(a.degree, n-1), a.queries, a.depth, a.seed)
                      for n in a.sizes], indent=2))

if __name__ == "__main__":
    main()
