"""Controlled event-driven sparse computation vs packed dense float32 reference."""
from __future__ import annotations
import argparse, json, random, statistics, time, tracemalloc
from array import array
from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable

@dataclass
class Measurement:
    n: int
    active: int
    degree: int
    sparse_ms: float
    dense_ms: float
    sparse_peak_kib: float
    dense_peak_kib: float
    sparse_edge_visits: int
    dense_terms: int
    sparse_packed_payload_bytes: int
    dense_float32_payload_bytes: int
    exact_match: float

class EventGraph:
    """Visit only outgoing edges attached to active nodes."""
    def __init__(self, n: int, max_edges_per_source: int = 32, rate: float = 0.25):
        self.n, self.cap, self.rate = n, max_edges_per_source, rate
        self.out: dict[int, dict[int, float]] = defaultdict(dict)
        self.edge_visits = 0
    def learn(self, sources: Iterable[int], targets: Iterable[int]) -> None:
        for src in set(sources):
            row = self.out[src]
            for dst in set(targets):
                if dst not in row and len(row) >= self.cap:
                    weakest = min(row, key=row.get)
                    if row[weakest] >= self.rate:
                        continue
                    del row[weakest]
                old = row.get(dst, 0.0)
                row[dst] = old + self.rate * (1.0 - old)
    def predict(self, active: Iterable[int], threshold: float = 0.2) -> set[int]:
        votes: dict[int, float] = defaultdict(float)
        for src in set(active):
            for dst, weight in self.out.get(src, {}).items():
                self.edge_visits += 1
                votes[dst] += weight
        return {dst for dst, score in votes.items() if score >= threshold}
    @property
    def edge_count(self) -> int:
        return sum(map(len, self.out.values()))

class DenseReference:
    """Contiguous packed float32 N-by-N matrix; scans all input coordinates."""
    def __init__(self, n: int):
        self.n = n
        self.weights = array("f", [0.0]) * (n * n)
        self.terms = 0
    def learn(self, sources: Iterable[int], targets: Iterable[int], rate: float = 0.25):
        for src in set(sources):
            for dst in set(targets):
                idx = src * self.n + dst
                old = self.weights[idx]
                self.weights[idx] = old + rate * (1.0 - old)
    def predict(self, active: Iterable[int], threshold: float = 0.2) -> set[int]:
        active_set, result = set(active), set()
        for dst in range(self.n):
            score = 0.0
            for src in range(self.n):
                self.terms += 1
                if src in active_set:
                    score += self.weights[src * self.n + dst]
            if score >= threshold:
                result.add(dst)
        return result

def make_cases(n: int, active: int, degree: int, seed: int = 7):
    rng = random.Random(seed)
    mapping = {src: set(rng.sample(range(active, n), degree)) for src in range(active)}
    expected = set().union(*mapping.values())
    return mapping, list(range(active)), expected

def run_case(n: int, active: int, degree: int, repeats: int = 3) -> Measurement:
    mapping, query, expected = make_cases(n, active, degree)
    sparse, dense = EventGraph(n, degree), DenseReference(n)
    for src, targets in mapping.items():
        sparse.learn([src], targets)
        dense.learn([src], targets)
    st, dt, sp, dp = [], [], 0.0, 0.0
    sr = dr = set()
    for _ in range(repeats):
        tracemalloc.start()
        t = time.perf_counter()
        sr = sparse.predict(query)
        st.append((time.perf_counter() - t) * 1000)
        sp = max(sp, tracemalloc.get_traced_memory()[1] / 1024)
        tracemalloc.stop()
        tracemalloc.start()
        t = time.perf_counter()
        dr = dense.predict(query)
        dt.append((time.perf_counter() - t) * 1000)
        dp = max(dp, tracemalloc.get_traced_memory()[1] / 1024)
        tracemalloc.stop()
    if sr != dr or sr != expected:
        raise AssertionError("Sparse and dense implementations disagree.")
    # Packed payload estimates exclude Python object/dict overhead and allocator metadata.
    sparse_payload = sparse.edge_count * 8 + n * 4  # dst+weight per edge; row-offset estimate
    dense_payload = n * n * 4  # float32
    return Measurement(n, active, degree, statistics.median(st), statistics.median(dt),
                       sp, dp, sparse.edge_visits, dense.terms, sparse_payload,
                       dense_payload, 1.0)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sizes", nargs="+", type=int, default=[128, 256, 512])
    p.add_argument("--active", type=int, default=8)
    p.add_argument("--degree", type=int, default=4)
    p.add_argument("--repeats", type=int, default=3)
    a = p.parse_args()
    rows = [run_case(n, min(a.active, n // 4), min(a.degree, n // 4), a.repeats) for n in a.sizes]
    print(json.dumps([r.__dict__ for r in rows], indent=2))

if __name__ == "__main__":
    main()
