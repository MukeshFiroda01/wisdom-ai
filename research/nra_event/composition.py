"""Balanced compositional relation benchmark; direct query edges are excluded."""
from __future__ import annotations
import argparse, json, random, time, tracemalloc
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
        reached, queue = {source}, deque([(source, 0)])
        while queue:
            node, depth = queue.popleft()
            if depth == max_depth:
                continue
            for nxt in self.edges.get(node, ()):
                self.edge_visits += 1
                if nxt not in reached:
                    reached.add(nxt)
                    queue.append((nxt, depth + 1))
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
            following = set()
            for node in frontier:
                for target in range(self.n):
                    self.scan_terms += 1
                    if self.matrix[node][target] and target not in reached:
                        reached.add(target)
                        following.add(target)
            frontier = following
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
    positive_composition_fraction: float

def build_graph(n: int, degree: int, seed: int):
    rng = random.Random(seed)
    return {(s, t) for s in range(n)
            for t in rng.sample([x for x in range(n) if x != s], min(degree, n - 1))}

def make_queries(edges, n: int, count: int, depth: int, seed: int):
    rng = random.Random(seed + 1)
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)
    def reachable(source):
        seen, queue = {source}, deque([(source, 0)])
        while queue:
            node, level = queue.popleft()
            if level == depth:
                continue
            for nxt in adj[node]:
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append((nxt, level + 1))
        seen.discard(source)
        return seen
    positives, negatives, seen_queries = [], [], set()
    half = count // 2
    # Positive examples: a two-hop path exists, but the query pair is not an edge.
    attempts = 0
    while len(positives) < half and attempts < count * 300:
        attempts += 1
        source = rng.randrange(n)
        first = list(adj[source])
        if not first:
            continue
        mid = rng.choice(first)
        second = list(adj[mid])
        if not second:
            continue
        target = rng.choice(second)
        pair = (source, target)
        if target == source or pair in edges or pair in seen_queries:
            continue
        positives.append((source, target, True))
        seen_queries.add(pair)
    # Negative examples: no path exists within the tested inference depth.
    attempts = 0
    while len(negatives) < count - half and attempts < count * 300:
        attempts += 1
        source, target = rng.randrange(n), rng.randrange(n)
        pair = (source, target)
        if source == target or pair in edges or pair in seen_queries:
            continue
        if target in reachable(source):
            continue
        negatives.append((source, target, False))
        seen_queries.add(pair)
    if len(positives) != half or len(negatives) != count - half:
        raise RuntimeError("Could not construct balanced positive/negative query set.")
    return positives + negatives

def run_case(n: int, degree: int, query_count: int, depth: int, seed: int):
    edges = build_graph(n, degree, seed)
    queries = make_queries(edges, n, query_count, depth, seed)
    sparse, dense = SparseRelationalMemory(n), DenseRelationalMemory(n)
    for a, b in edges:
        sparse.learn(a, b)
        dense.learn(a, b)
    labels = [label for _, _, label in queries]
    def timed(model):
        tracemalloc.start()
        start = time.perf_counter()
        predictions = [target in model.infer(source, depth) for source, target, _ in queries]
        elapsed = (time.perf_counter() - start) * 1000
        peak = tracemalloc.get_traced_memory()[1] / 1024
        tracemalloc.stop()
        return predictions, elapsed, peak
    sp, st, sm = timed(sparse)
    dp, dt, dm = timed(dense)
    if sp != dp or sp != labels:
        raise AssertionError("Implementations disagree with balanced query labels.")
    return Result(n, len(edges), len(queries), st, dt, sm, dm,
                  sparse.edge_visits, dense.scan_terms,
                  sum(p == y for p, y in zip(sp, labels)) / len(labels),
                  sum(labels) / len(labels)).__dict__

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
