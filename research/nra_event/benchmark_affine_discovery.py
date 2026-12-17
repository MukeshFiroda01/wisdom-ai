"""Deterministic held-out controls for bounded affine primitive discovery.

This benchmark tests only the declared integer-affine hypothesis family. It is
not evidence of open-ended primitive discovery or general-purpose efficiency.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from pathlib import Path
from typing import Any

from research.nra_event.behavioral_primitive_discovery import (
    compose_affine_primitives,
    discover_affine_primitive,
    verify_primitive,
)


def _distinct_inputs(rng: random.Random, count: int, excluded: set[int]) -> tuple[int, ...]:
    pool = [value for value in range(-50, 51) if value not in excluded]
    return tuple(rng.sample(pool, count))


def run_benchmark(
    seeds: list[int], *, tasks_per_condition: int = 20, coefficient_bound: int = 8
) -> dict[str, Any]:
    """Run positive affine, quadratic negative, and corrupted-label controls."""
    if not seeds:
        raise ValueError("at least one seed is required")
    if tasks_per_condition < 1:
        raise ValueError("tasks_per_condition must be positive")

    seed_results = []
    elapsed = []
    for seed in seeds:
        rng = random.Random(seed)
        positive_success = 0
        quadratic_rejections = 0
        corrupted_rejections = 0
        composition_success = 0
        composition_by_depth = {depth: {"success": 0, "tasks": 0} for depth in range(2, 6)}

        for _ in range(tasks_per_condition):
            a = rng.randint(-coefficient_bound, coefficient_bound)
            b = rng.randint(-coefficient_bound, coefficient_bound)
            train_x = _distinct_inputs(rng, 4, set())
            holdout_x = _distinct_inputs(rng, 4, set(train_x))
            train = tuple((x, a * x + b) for x in train_x)
            holdout = tuple((x, a * x + b) for x in holdout_x)

            started = time.perf_counter()
            primitive = discover_affine_primitive(
                train, coefficient_bound=coefficient_bound
            )
            elapsed.append(time.perf_counter() - started)
            if verify_primitive(primitive, holdout):
                positive_success += 1

            # A non-zero quadratic cannot agree with an affine function at
            # four distinct x values, so this is a decisive negative control.
            qa = rng.choice((-2, -1, 1, 2))
            qb = rng.randint(-coefficient_bound, coefficient_bound)
            qc = rng.randint(-coefficient_bound, coefficient_bound)
            quadratic = tuple((x, qa * x * x + qb * x + qc) for x in train_x)
            try:
                discover_affine_primitive(
                    quadratic, coefficient_bound=coefficient_bound * 4
                )
            except ValueError:
                quadratic_rejections += 1

            corrupted = list(train)
            index = rng.randrange(len(corrupted))
            x, y = corrupted[index]
            corrupted[index] = (x, y + rng.choice((-3, -2, 2, 3)))
            try:
                discover_affine_primitive(
                    tuple(corrupted), coefficient_bound=coefficient_bound
                )
            except ValueError:
                corrupted_rejections += 1

            # Each component is discovered independently; the composed rule
            # is evaluated on inputs absent from every component's examples.
            depth = rng.randint(2, 5)
            discovered = []
            ground_truth_components: list[tuple[int, int]] = []
            composition_train_inputs: set[int] = set()
            for _component in range(depth):
                component_a = rng.randint(-coefficient_bound, coefficient_bound)
                component_b = rng.randint(-coefficient_bound, coefficient_bound)
                component_x = _distinct_inputs(rng, 3, composition_train_inputs)
                composition_train_inputs.update(component_x)
                component_examples = tuple(
                    (x, component_a * x + component_b) for x in component_x
                )
                discovered.append(
                    discover_affine_primitive(
                        component_examples, coefficient_bound=coefficient_bound
                    )
                )
                ground_truth_components.append((component_a, component_b))
            fused = discovered[0]
            for component in discovered[1:]:
                fused = compose_affine_primitives(fused, component)
            composition_holdout = _distinct_inputs(rng, 5, composition_train_inputs)
            exact = True
            for x in composition_holdout:
                ground_truth_value = x
                for component_a, component_b in ground_truth_components:
                    ground_truth_value = component_a * ground_truth_value + component_b
                if fused(x) != ground_truth_value:
                    exact = False
                    break
            if exact:
                composition_success += 1
                composition_by_depth[depth]["success"] += 1
            composition_by_depth[depth]["tasks"] += 1

        seed_results.append({
            "seed": seed,
            "positive_exact_holdout": positive_success,
            "positive_total": tasks_per_condition,
            "quadratic_rejected": quadratic_rejections,
            "quadratic_total": tasks_per_condition,
            "corrupted_rejected": corrupted_rejections,
            "corrupted_total": tasks_per_condition,
            "composition_exact": composition_success,
            "composition_total": tasks_per_condition,
            "composition_by_depth": composition_by_depth,
        })

    positive_total = len(seeds) * tasks_per_condition
    negative_total = positive_total * 2
    positive_success = sum(item["positive_exact_holdout"] for item in seed_results)
    composition_success = sum(item["composition_exact"] for item in seed_results)
    composition_total = positive_total
    composition_by_depth = {depth: {"success": 0, "tasks": 0} for depth in range(2, 6)}
    for item in seed_results:
        for depth, counts in item["composition_by_depth"].items():
            composition_by_depth[depth]["success"] += counts["success"]
            composition_by_depth[depth]["tasks"] += counts["tasks"]
    rejected = sum(
        item["quadratic_rejected"] + item["corrupted_rejected"]
        for item in seed_results
    )
    return {
        "benchmark": "bounded_integer_affine_discovery_controls",
        "scope": "synthetic controlled family; not open-ended discovery",
        "seeds": seeds,
        "tasks_per_condition_per_seed": tasks_per_condition,
        "coefficient_bound": coefficient_bound,
        "positive": {
            "exact_holdout_successes": positive_success,
            "tasks": positive_total,
            "accuracy": positive_success / positive_total,
        },
        "composition": {
            "exact_holdout_successes": composition_success,
            "tasks": composition_total,
            "accuracy": composition_success / composition_total,
            "by_depth": composition_by_depth,
            "note": "independently discovered affine components; synthetic composition family only",
        },
        "negative_controls": {
            "rejected": rejected,
            "tasks": negative_total,
            "false_acceptances": negative_total - rejected,
            "false_acceptance_rate": (negative_total - rejected) / negative_total,
        },
        "discovery_time_seconds": {
            "median": statistics.median(elapsed),
            "p95": sorted(elapsed)[min(len(elapsed) - 1, int(0.95 * len(elapsed)))],
            "measurements": len(elapsed),
            "note": "discovery-only timing; excludes process startup and is not a baseline comparison",
        },
        "per_seed": seed_results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(30)))
    parser.add_argument("--tasks-per-condition", type=int, default=20)
    parser.add_argument("--coefficient-bound", type=int, default=8)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run_benchmark(
        args.seeds,
        tasks_per_condition=args.tasks_per_condition,
        coefficient_bound=args.coefficient_bound,
    )
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
