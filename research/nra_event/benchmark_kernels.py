"""Fair sparse-event vs optimized NumPy/SciPy kernel benchmark.

All implementations use the same float32 weighted adjacency matrix and
threshold. Build time is reported separately from repeated inference time.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from collections import defaultdict
from typing import Iterable

import numpy as np
from scipy.sparse import csr_matrix


class EventKernel:
    def __init__(self, n: int, edges: list[tuple[int, int, float]]) -> None:
        self.rows: dict[int, list[tuple[int, float]]] = defaultdict(list)
        for source, target, weight in edges:
            self.rows[source].append((target, weight))
        self.n = n
        self.edge_visits = 0

    def infer(self, active: Iterable[int], threshold: float) -> np.ndarray:
        scores = np.zeros(self.n, dtype=np.float32)
        for source in active:
            for target, weight in self.rows.get(int(source), ()):
                self.edge_visits += 1
                scores[target] += weight
        return scores >= threshold


def make_edges(n: int, degree: int, seed: int) -> list[tuple[int, int, float]]:
    rng = random.Random(seed)
    edges = []
    for source in range(n):
        candidates = [node for node in range(n) if node != source]
        for target in rng.sample(candidates, min(degree, len(candidates))):
            edges.append((source, target, 0.25))
    return edges


def median_ms(fn, repeats: int) -> float:
    fn()  # warm-up
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - start) * 1000)
    return round(statistics.median(samples), 4)


def run_case(n: int, degree: int, active_count: int, repeats: int, seed: int) -> dict:
    edges = make_edges(n, degree, seed)
    active = np.arange(min(active_count, n), dtype=np.int32)
    threshold = np.float32(0.2)

    start = time.perf_counter()
    event = EventKernel(n, edges)
    event_build_ms = (time.perf_counter() - start) * 1000

    start = time.perf_counter()
    dense = np.zeros((n, n), dtype=np.float32)
    if edges:
        src, dst, weights = zip(*edges)
        dense[np.asarray(src), np.asarray(dst)] = np.asarray(weights, dtype=np.float32)
    dense_build_ms = (time.perf_counter() - start) * 1000

    start = time.perf_counter()
    # CSR over the transposed adjacency supports A.T @ active_vector.
    csr = csr_matrix(dense.T)
    csr_build_ms = (time.perf_counter() - start) * 1000

    active_vector = np.zeros(n, dtype=np.float32)
    active_vector[active] = 1.0

    event_fn = lambda: event.infer(active, threshold)
    dense_fn = lambda: (dense.T @ active_vector) >= threshold
    csr_fn = lambda: (csr @ active_vector) >= threshold

    event_result, dense_result, csr_result = event_fn(), dense_fn(), csr_fn()
    if not (np.array_equal(event_result, dense_result)
            and np.array_equal(event_result, csr_result)):
        raise AssertionError("Event, NumPy dense, and SciPy CSR outputs differ.")

    event_ms = median_ms(event_fn, repeats)
    dense_ms = median_ms(dense_fn, repeats)
    csr_ms = median_ms(csr_fn, repeats)
    # Count logical work for one inference, not warm-up/repeated timing calls.
    event.edge_visits = 0
    event.infer(active, threshold)
    nnz = len(edges)
    return {
        "nodes": n,
        "edges": nnz,
        "density": round(nnz / (n * n), 6),
        "active_nodes": len(active),
        "active_fraction": round(len(active) / n, 6),
        "exact_output_equivalence": True,
        "build_ms": {
            "event_index": round(event_build_ms, 4),
            "numpy_dense": round(dense_build_ms, 4),
            "scipy_csr": round(csr_build_ms, 4),
        },
        "median_inference_ms": {
            "event": event_ms,
            "numpy_dense_blas": dense_ms,
            "scipy_csr": csr_ms,
        },
        "event_edge_visits": event.edge_visits,
        "csr_nnz": int(csr.nnz),
        "dense_float32_payload_bytes": int(dense.nbytes),
        "csr_data_indices_indptr_bytes": int(csr.data.nbytes + csr.indices.nbytes + csr.indptr.nbytes),
        "note": "Build costs are separate; inference excludes build. Results are hardware/library dependent. Event Python-object memory is not represented by its edge payload."
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[256, 512, 1024])
    parser.add_argument("--degree", type=int, default=8)
    parser.add_argument("--active", type=int, default=8)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--seed", type=int, default=23)
    args = parser.parse_args()
    print(json.dumps([
        run_case(n, min(args.degree, n - 1), min(args.active, n), args.repeats, args.seed)
        for n in args.sizes
    ], indent=2))


if __name__ == "__main__":
    main()
