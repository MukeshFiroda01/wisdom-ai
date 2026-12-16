"""Benchmark incremental activation updates against full recomputation.

The timed operation includes output materialization for both implementations.
Graph/state construction is excluded and reported separately by design.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from collections import defaultdict

from research.nra_event.incremental_activation import IncrementalActivation


def make_graph(n: int, degree: int, seed: int) -> list[tuple[int, int, float]]:
    rng = random.Random(seed)
    edges: list[tuple[int, int, float]] = []
    for source in range(n):
        targets = rng.sample([i for i in range(n) if i != source], min(degree, n - 1))
        edges.extend((source, target, 0.25) for target in targets)
    return edges


def recompute(
    n: int, rows: dict[int, list[tuple[int, float]]], active: list[bool], threshold: float
) -> list[bool]:
    scores = [0.0] * n
    for source, is_active in enumerate(active):
        if is_active:
            for target, weight in rows.get(source, ()):
                scores[target] += weight
    return [score >= threshold for score in scores]


def median_operation_ms(factory, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        operation = factory()
        start = time.perf_counter()
        operation()
        samples.append((time.perf_counter() - start) * 1000)
    return round(statistics.median(samples), 4)


def run_case(n: int, degree: int, active_fraction: float,
             changed_fraction: float, repeats: int, seed: int) -> dict:
    edges = make_graph(n, degree, seed)
    rows: dict[int, list[tuple[int, float]]] = defaultdict(list)
    for source, target, weight in edges:
        rows[source].append((target, weight))
    rng = random.Random(seed + n + degree)
    active_count = max(1, min(n, round(n * active_fraction)))
    initial = set(rng.sample(range(n), active_count))
    change_count = max(1, min(n, round(n * changed_fraction)))
    changed = rng.sample([i for i in range(n) if i not in initial] or list(range(n)),
                         min(change_count, n - len(initial)) if len(initial) < n else 1)
    # All selected sources switch from inactive to active; avoids no-op timing.
    changes = [(source, True) for source in changed]
    initial_list = sorted(initial)
    threshold = 0.2

    def incremental_factory():
        state = IncrementalActivation(n, edges, threshold, initial_list)
        return lambda: state.update(changes)

    def full_factory():
        active = [i in initial for i in range(n)]

        def operation():
            for source, new_state in changes:
                active[source] = new_state
            return recompute(n, rows, active, threshold)
        return operation

    # Validate exact output equivalence before collecting timing.
    inc_state = IncrementalActivation(n, edges, threshold, initial_list)
    inc_result = inc_state.update(changes)
    full_result = full_factory()()
    if inc_result != full_result:
        raise AssertionError("Incremental and full-recompute outputs differ.")

    incremental_ms = median_operation_ms(incremental_factory, repeats)
    full_ms = median_operation_ms(full_factory, repeats)
    return {
        "nodes": n,
        "edges": len(edges),
        "degree": degree,
        "initial_active_fraction": round(len(initial) / n, 4),
        "changed_sources": len(changes),
        "changed_fraction": round(len(changes) / n, 4),
        "exact_output_equivalence": True,
        "median_update_plus_full_output_ms": {
            "incremental": incremental_ms,
            "full_recompute": full_ms,
        },
        "speedup_full_over_incremental": (
            round(full_ms / incremental_ms, 3) if incremental_ms else None
        ),
        "note": (
            "State and graph construction are excluded from timed operations. "
            "Incremental timing includes full output-vector materialization; "
            "full recomputation uses a straightforward Python reference loop. "
            "Synthetic graph, machine-specific timings; not a production claim."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[256, 1024])
    parser.add_argument("--degrees", nargs="+", type=int, default=[4, 16])
    parser.add_argument("--active-fractions", nargs="+", type=float, default=[0.01, 0.25])
    parser.add_argument("--changed-fractions", nargs="+", type=float, default=[0.01, 0.1, 0.5])
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--seed", type=int, default=41)
    args = parser.parse_args()

    results = []
    for n in args.sizes:
        for degree in args.degrees:
            for active_fraction in args.active_fractions:
                for changed_fraction in args.changed_fractions:
                    results.append(run_case(
                        n, min(degree, n - 1), active_fraction,
                        changed_fraction, args.repeats, args.seed
                    ))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
