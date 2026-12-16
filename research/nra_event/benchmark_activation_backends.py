"""Compare incremental NRA activation updates with NumPy dense and SciPy CSR.

All backends use the same target-by-source weighted adjacency matrix and the
same source-state changes. Build and steady-state update costs are separated.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from collections import defaultdict

import numpy as np
from scipy.sparse import csr_matrix

from research.nra_event.incremental_activation import IncrementalActivation


def make_graph(n: int, degree: int, seed: int):
    rng = random.Random(seed)
    edges: list[tuple[int, int, float]] = []
    rows: dict[int, list[tuple[int, float]]] = defaultdict(list)
    for source in range(n):
        targets = rng.sample([i for i in range(n) if i != source],
                             min(degree, n - 1))
        for target in targets:
            edges.append((source, target, 0.25))
            rows[source].append((target, 0.25))
    return edges, rows


def median_once(factory, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        operation = factory()
        start = time.perf_counter()
        operation()
        samples.append((time.perf_counter() - start) * 1000)
    return round(statistics.median(samples), 4)


def timed_build(factory, repeats: int):
    samples = []
    value = None
    for _ in range(repeats):
        start = time.perf_counter()
        value = factory()
        samples.append((time.perf_counter() - start) * 1000)
    return value, round(statistics.median(samples), 4)


def run_case(n: int, degree: int, active_fraction: float,
             changed_fraction: float, repeats: int, seed: int) -> dict:
    edges, rows = make_graph(n, degree, seed)
    rng = random.Random(seed + n + degree)
    active_count = max(1, min(n - 1, round(n * active_fraction)))
    initial = set(rng.sample(range(n), active_count))
    inactive = [node for node in range(n) if node not in initial]
    change_count = max(1, min(len(inactive), round(n * changed_fraction)))
    changed = rng.sample(inactive, change_count)
    initial_sorted = sorted(initial)
    threshold = np.float32(0.3)
    initial_vector = np.zeros(n, dtype=np.float32)
    initial_vector[initial_sorted] = 1.0
    src = np.fromiter((edge[0] for edge in edges), dtype=np.int32)
    dst = np.fromiter((edge[1] for edge in edges), dtype=np.int32)
    weights = np.fromiter((edge[2] for edge in edges), dtype=np.float32)

    def build_incremental():
        return IncrementalActivation(n, edges, float(threshold), initial_sorted)

    incremental, incremental_build_ms = timed_build(build_incremental, repeats)

    def build_dense():
        matrix = np.zeros((n, n), dtype=np.float32)
        matrix[dst, src] = weights
        return matrix

    dense, dense_build_ms = timed_build(build_dense, repeats)

    def build_csr():
        return csr_matrix((weights, (dst, src)), shape=(n, n), dtype=np.float32)

    sparse, csr_build_ms = timed_build(build_csr, repeats)

    # Reference result after applying the exact same activation batch.
    expected_active = initial_vector.copy()
    expected_active[changed] = 1.0
    dense_reference = (dense @ expected_active) >= threshold
    csr_reference = (sparse @ expected_active) >= threshold
    incremental_reference = build_incremental()
    prior_output = incremental_reference.outputs()
    delta = incremental_reference.update_deltas([(node, True) for node in changed])
    reconstructed = prior_output.copy()
    for target, value in delta.items():
        reconstructed[target] = value
    if not (np.array_equal(dense_reference, csr_reference)
            and np.array_equal(dense_reference, np.asarray(reconstructed, dtype=bool))
            and np.array_equal(dense_reference,
                               np.asarray(incremental_reference.outputs(), dtype=bool))):
        raise AssertionError("Backend outputs are not exactly equivalent.")

    def incremental_factory():
        state = build_incremental()
        return lambda: state.update([(node, True) for node in changed])

    def delta_factory():
        state = build_incremental()
        return lambda: state.update_deltas([(node, True) for node in changed])

    def dense_factory():
        active = initial_vector.copy()
        def operation():
            active[changed] = 1.0
            return (dense @ active) >= threshold
        return operation

    def csr_factory():
        active = initial_vector.copy()
        def operation():
            active[changed] = 1.0
            return (sparse @ active) >= threshold
        return operation

    changed_edges = sum(len(rows.get(node, ())) for node in changed)
    return {
        "nodes": n,
        "edges": len(edges),
        "degree": degree,
        "initial_active_fraction": round(len(initial) / n, 4),
        "changed_sources": len(changed),
        "changed_fraction": round(len(changed) / n, 4),
        "changed_source_edges": changed_edges,
        "changed_output_targets": len(delta),
        "exact_output_equivalence": True,
        "median_build_ms": {
            "nra_incremental_state": incremental_build_ms,
            "numpy_dense_matrix": dense_build_ms,
            "scipy_csr_direct_from_edges": csr_build_ms,
        },
        "median_update_ms": {
            "nra_incremental_full_output": median_once(incremental_factory, repeats),
            "nra_incremental_sparse_delta": median_once(delta_factory, repeats),
            "numpy_dense_blas_recompute": median_once(dense_factory, repeats),
            "scipy_csr_recompute": median_once(csr_factory, repeats),
        },
        "payload_bytes": {
            "numpy_dense": int(dense.nbytes),
            "scipy_csr_data_indices_indptr": int(
                sparse.data.nbytes + sparse.indices.nbytes + sparse.indptr.nbytes
            ),
            "nra_edge_payload_estimate_only": int(len(edges) * 3 * 8),
        },
        "memory_note": (
            "Payload estimates exclude Python object overhead and allocator costs; "
            "process RSS is not measured by this benchmark."
        ),
        "timing_note": (
            "Build is reported separately; update timing includes output-vector "
            "materialization for full-output backends. Synthetic graph, "
            "machine/library-specific medians."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[256, 1024, 4096])
    parser.add_argument("--degrees", nargs="+", type=int, default=[4, 16])
    parser.add_argument("--active-fractions", nargs="+", type=float, default=[0.01, 0.25])
    parser.add_argument("--changed-fractions", nargs="+", type=float,
                        default=[0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed", type=int, default=71)
    args = parser.parse_args()

    results = []
    for n in args.sizes:
        for degree in args.degrees:
            for active in args.active_fractions:
                for changed in args.changed_fractions:
                    results.append(run_case(n, min(degree, n - 1), active,
                                            changed, args.repeats, args.seed))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
