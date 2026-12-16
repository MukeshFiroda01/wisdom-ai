"""Measure sparse output-delta updates versus full output materialization."""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from collections import defaultdict

from research.nra_event.incremental_activation import IncrementalActivation


def build(n: int, degree: int, seed: int):
    rng = random.Random(seed)
    edges = []
    rows = defaultdict(list)
    for source in range(n):
        for target in rng.sample([i for i in range(n) if i != source], min(degree, n - 1)):
            edges.append((source, target, 0.25))
            rows[source].append((target, 0.25))
    return edges, rows


def full_recompute(n: int, rows, active: list[bool], threshold: float):
    scores = [0.0] * n
    for source, enabled in enumerate(active):
        if enabled:
            for target, weight in rows.get(source, ()):
                scores[target] += weight
    return [score >= threshold for score in scores]


def median_ms(factory, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        operation = factory()
        start = time.perf_counter()
        operation()
        samples.append((time.perf_counter() - start) * 1000)
    return round(statistics.median(samples), 4)


def run_case(n: int, degree: int, active_fraction: float,
             changed_fraction: float, repeats: int, seed: int):
    edges, rows = build(n, degree, seed)
    rng = random.Random(seed + n + degree)
    active_count = max(1, min(n - 1, round(n * active_fraction)))
    initial = set(rng.sample(range(n), active_count))
    inactive = [node for node in range(n) if node not in initial]
    change_count = max(1, min(len(inactive), round(n * changed_fraction)))
    changed = rng.sample(inactive, change_count)
    changes = [(source, True) for source in changed]
    initial_list = sorted(initial)
    threshold = 0.3

    def make_state():
        return IncrementalActivation(n, edges, threshold, initial_list)

    def delta_factory():
        state = make_state()
        return lambda: state.update_deltas(changes)

    def full_output_factory():
        state = make_state()
        return lambda: state.update(changes)

    def recompute_factory():
        active = [node in initial for node in range(n)]
        def operation():
            for source, enabled in changes:
                active[source] = enabled
            return full_recompute(n, rows, active, threshold)
        return operation

    # Verify sparse deltas reconstruct the exact complete output vector.
    state = make_state()
    prior = state.outputs()
    delta = state.update_deltas(changes)
    reconstructed = prior.copy()
    for target, value in delta.items():
        reconstructed[target] = value
    reference = recompute_factory()()
    if reconstructed != reference or state.outputs() != reference:
        raise AssertionError("Output deltas do not reconstruct full recomputation.")

    return {
        "nodes": n,
        "edges": len(edges),
        "degree": degree,
        "initial_active_fraction": round(len(initial) / n, 4),
        "changed_sources": len(changes),
        "changed_fraction": round(len(changes) / n, 4),
        "changed_output_targets": len(delta),
        "exact_output_equivalence": True,
        "median_ms": {
            "incremental_sparse_output_delta": median_ms(delta_factory, repeats),
            "incremental_full_output_vector": median_ms(full_output_factory, repeats),
            "full_recomputation_full_output": median_ms(recompute_factory, repeats),
        },
        "note": (
            "Sparse-delta API returns only threshold transitions; its consumer "
            "must retain prior output state. Full-output methods materialize N "
            "booleans. Construction excluded; synthetic Python benchmark."
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[256, 1024, 4096])
    parser.add_argument("--degrees", nargs="+", type=int, default=[4, 16])
    parser.add_argument("--active-fractions", nargs="+", type=float, default=[0.01, 0.25])
    parser.add_argument("--changed-fractions", nargs="+", type=float, default=[0.01, 0.1, 0.5])
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--seed", type=int, default=53)
    args = parser.parse_args()
    results = []
    for n in args.sizes:
        for degree in args.degrees:
            for active in args.active_fractions:
                for changed in args.changed_fractions:
                    results.append(run_case(n, min(degree, n - 1), active, changed,
                                            args.repeats, args.seed))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
