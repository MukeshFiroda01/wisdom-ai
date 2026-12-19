"""Seeded controls for bounded non-affine polynomial primitive discovery.

This benchmark evaluates a declared univariate integer-polynomial family only.
It does not establish open-ended program discovery or computational advantage.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from pathlib import Path
from typing import Any

from research.nra_event.behavioral_polynomial_discovery import (
    compose_polynomial_primitives,
    discover_polynomial_primitive,
)


def _sample_inputs(rng: random.Random, count: int, excluded: set[int]) -> tuple[int, ...]:
    candidates = [value for value in range(-20, 21) if value not in excluded]
    return tuple(rng.sample(candidates, count))


def run_benchmark(
    seeds: list[int], *, tasks_per_seed: int = 20, coefficient_bound: int = 5
) -> dict[str, Any]:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty and unique")
    if tasks_per_seed < 1 or coefficient_bound < 1:
        raise ValueError("tasks_per_seed and coefficient_bound must be positive")

    per_seed = []
    discovery_times = []
    for seed in seeds:
        rng = random.Random(seed)
        positive = 0
        quartic_rejected = 0
        near_boundary_rejected = 0
        ambiguous_abstained = 0
        corrupted_rejected = 0
        multi_noise_rejected = 0
        non_polynomial_rejected = {"absolute_value": 0, "modulo": 0, "floor_quadratic": 0}
        adversarial_rejected = 0
        composition_success = 0
        depth_counts = {2: {"success": 0, "tasks": 0}, 3: {"success": 0, "tasks": 0}}

        for _ in range(tasks_per_seed):
            degree = rng.choice((2, 3))
            coefficients = [rng.randint(-coefficient_bound, coefficient_bound) for _ in range(degree + 1)]
            if coefficients[-1] == 0:
                coefficients[-1] = rng.choice((-coefficient_bound, coefficient_bound))

            train_x = _sample_inputs(rng, 5, set())
            holdout_x = _sample_inputs(rng, 3, set(train_x))
            train = tuple((x, sum(c * x**power for power, c in enumerate(coefficients))) for x in train_x)
            holdout = tuple((x, sum(c * x**power for power, c in enumerate(coefficients))) for x in holdout_x)

            started = time.perf_counter()
            learned = discover_polynomial_primitive(
                train, max_degree=3, coefficient_bound=coefficient_bound
            )
            discovery_times.append(time.perf_counter() - started)
            if all(learned(x) == y for x, y in holdout):
                positive += 1

            # Generate a fresh out-of-class quartic for every trial. Reusing
            # one fixed function and one fixed input set would turn repeated
            # checks into pseudo-replication, overstating negative-control size.
            quartic_coefficients = [
                rng.randint(-coefficient_bound, coefficient_bound)
                for _ in range(4)
            ] + [rng.choice((-1, 1))]
            quartic_x = _sample_inputs(rng, 6, set())
            quartic_rows = tuple(
                (
                    x,
                    sum(
                        coefficient * x**power
                        for power, coefficient in enumerate(quartic_coefficients)
                    ),
                )
                for x in quartic_x
            )
            try:
                discover_polynomial_primitive(
                    quartic_rows, max_degree=3, coefficient_bound=coefficient_bound * 100
                )
            except ValueError:
                quartic_rejected += 1

            # Near-boundary null: a quartic with the smallest possible nonzero
            # leading integer coefficient and small lower-order coefficients.
            # Random distinct inputs prevent a fixed-design benchmark artifact.
            # Six observations still overdetermine the degree-three candidate.
            near_coefficients = [rng.randint(-1, 1) for _ in range(4)] + [rng.choice((-1, 1))]
            near_x = _sample_inputs(rng, 6, set())
            near_rows = tuple(
                (x, sum(c * x**power for power, c in enumerate(near_coefficients)))
                for x in near_x
            )
            try:
                discover_polynomial_primitive(
                    near_rows, max_degree=3, coefficient_bound=coefficient_bound * 100
                )
            except ValueError:
                near_boundary_rejected += 1
            # Three observations cannot identify a degree-three polynomial.
            # The correct safe behaviour is abstention, not a guessed rule.
            try:
                discover_polynomial_primitive(
                    train[:3], max_degree=3, coefficient_bound=coefficient_bound
                )
            except ValueError:
                ambiguous_abstained += 1
            # Multi-point low-amplitude noise control. Two independently
            # selected observations receive +/-1 perturbations. The current
            # learner is exact, so it must reject inconsistent observations;
            # this measures noise detection, not noise-tolerant recovery.
            noisy_x = _sample_inputs(rng, 7, set())
            noisy_coefficients = [
                rng.randint(-coefficient_bound, coefficient_bound)
                for _ in range(rng.choice((2, 3, 4)))
            ]
            if len(noisy_coefficients) > 1 and noisy_coefficients[-1] == 0:
                noisy_coefficients[-1] = 1
            noisy_rows = [
                (value, sum(c * value**power for power, c in enumerate(noisy_coefficients)))
                for value in noisy_x
            ]
            for noisy_index in rng.sample(range(len(noisy_rows)), 2):
                value, observed = noisy_rows[noisy_index]
                noisy_rows[noisy_index] = (value, observed + rng.choice((-1, 1)))
            try:
                discover_polynomial_primitive(
                    tuple(noisy_rows), max_degree=3, coefficient_bound=coefficient_bound * 100
                )
            except ValueError:
                multi_noise_rejected += 1

            # Distinct non-polynomial null families. Use a fixed symmetric
            # domain with enough points to expose local polynomial mimicry.
            nonpoly_x = tuple(sorted(rng.sample(range(-20, 21), 13)))
            # Each trial gets fresh inputs and family parameters to avoid
            # pseudo-replication of one fixed null dataset.
            modulo_base = rng.randint(3, 9)
            floor_divisor = rng.randint(2, 7)
            nonpoly_functions = {
                "absolute_value": abs,
                "modulo": lambda value: value % modulo_base,
                "floor_quadratic": lambda value: (value * value) // floor_divisor,
            }
            for family, function in nonpoly_functions.items():
                nonpoly_rows = tuple((value, function(value)) for value in nonpoly_x)
                try:
                    discover_polynomial_primitive(
                        nonpoly_rows, max_degree=3, coefficient_bound=10_000
                    )
                except ValueError:
                    non_polynomial_rejected[family] += 1

            # Adversarial holdout corruption: the first four rows define a
            # valid cubic candidate; later rows must expose the deliberate lie.
            adversarial_x = _sample_inputs(rng, 6, set())
            adversarial_coefficients = [
                rng.randint(-5, 5) for _ in range(4)
            ]
            adversarial_rows = [
                (
                    value,
                    sum(
                        coefficient * value**power
                        for power, coefficient in enumerate(adversarial_coefficients)
                    ),
                )
                for value in adversarial_x
            ]
            adversarial_rows[-1] = (adversarial_rows[-1][0], adversarial_rows[-1][1] + 1)
            try:
                discover_polynomial_primitive(
                    tuple(adversarial_rows), max_degree=3, coefficient_bound=100
                )
            except ValueError:
                adversarial_rejected += 1

            corrupted = list(train)
            index = rng.randrange(len(corrupted))
            x, y = corrupted[index]
            corrupted[index] = (x, y + rng.choice((-7, -3, 3, 7)))
            try:
                discover_polynomial_primitive(
                    tuple(corrupted), max_degree=3, coefficient_bound=coefficient_bound * 100
                )
            except ValueError:
                corrupted_rejected += 1

            # Discover components from separate observations, then compose
            # as a pipeline. Test only on inputs absent from both datasets.
            depth = rng.choice((2, 3))
            components = []
            ground_truth_components: list[tuple[int, ...]] = []
            seen: set[int] = set()
            for _component in range(depth):
                component_degree = rng.choice((1, 2))
                component_coeffs = [
                    rng.randint(-2, 2) for _ in range(component_degree + 1)
                ]
                if component_coeffs[-1] == 0:
                    component_coeffs[-1] = 1
                component_x = _sample_inputs(rng, 5, seen)
                seen.update(component_x)
                component_rows = tuple(
                    (value, sum(c * value**power for power, c in enumerate(component_coeffs)))
                    for value in component_x
                )
                components.append(
                    discover_polynomial_primitive(
                        component_rows, max_degree=2, coefficient_bound=2
                    )
                )
                ground_truth_components.append(tuple(component_coeffs))
            pipeline = components[0]
            for component in components[1:]:
                pipeline = compose_polynomial_primitives(pipeline, component)
            holdout_inputs = _sample_inputs(rng, 4, seen)
            exact = True
            for value in holdout_inputs:
                expected = value
                for coefficients in ground_truth_components:
                    expected = sum(
                        coefficient * expected**power
                        for power, coefficient in enumerate(coefficients)
                    )
                if pipeline(value) != expected:
                    exact = False
                    break
            depth_counts[depth]["tasks"] += 1
            if exact:
                composition_success += 1
                depth_counts[depth]["success"] += 1

        per_seed.append({
            "seed": seed,
            "positive_holdout_success": positive,
            "positive_tasks": tasks_per_seed,
            "quartic_rejected": quartic_rejected,
            "quartic_tasks": tasks_per_seed,
            "near_boundary_rejected": near_boundary_rejected,
            "near_boundary_tasks": tasks_per_seed,
            "ambiguous_abstained": ambiguous_abstained,
            "ambiguous_tasks": tasks_per_seed,
            "corrupted_rejected": corrupted_rejected,
            "corrupted_tasks": tasks_per_seed,
            "multi_noise_rejected": multi_noise_rejected,
            "multi_noise_tasks": tasks_per_seed,
            "non_polynomial_rejected": non_polynomial_rejected,
            "non_polynomial_tasks_per_family": tasks_per_seed,
            "adversarial_rejected": adversarial_rejected,
            "adversarial_tasks": tasks_per_seed,
            "composition_success": composition_success,
            "composition_tasks": tasks_per_seed,
            "composition_by_depth": depth_counts,
        })

    positive_total = len(seeds) * tasks_per_seed
    positive_success = sum(row["positive_holdout_success"] for row in per_seed)
    quartic_rejected = sum(row["quartic_rejected"] for row in per_seed)
    near_boundary_rejected = sum(row["near_boundary_rejected"] for row in per_seed)
    ambiguous_abstained = sum(row["ambiguous_abstained"] for row in per_seed)
    corrupted_rejected = sum(row["corrupted_rejected"] for row in per_seed)
    multi_noise_rejected = sum(row["multi_noise_rejected"] for row in per_seed)
    non_polynomial_rejected = {
        family: sum(row["non_polynomial_rejected"][family] for row in per_seed)
        for family in ("absolute_value", "modulo", "floor_quadratic")
    }
    adversarial_rejected = sum(row["adversarial_rejected"] for row in per_seed)
    composition_success = sum(row["composition_success"] for row in per_seed)
    by_depth = {2: {"success": 0, "tasks": 0}, 3: {"success": 0, "tasks": 0}}
    for row in per_seed:
        for depth, values in row["composition_by_depth"].items():
            by_depth[depth]["success"] += values["success"]
            by_depth[depth]["tasks"] += values["tasks"]

    return {
        "benchmark": "bounded_non_affine_polynomial_discovery",
        "scope": "synthetic integer polynomial family, degree at most three",
        "seeds": seeds,
        "tasks_per_seed": tasks_per_seed,
        "positive": {
            "success": positive_success,
            "tasks": positive_total,
            "accuracy": positive_success / positive_total,
        },
        "negative_controls": {
            "quartic_rejected": quartic_rejected,
            "quartic_tasks": positive_total,
            "quartic_false_acceptances": positive_total - quartic_rejected,
            "near_boundary_rejected": near_boundary_rejected,
            "near_boundary_tasks": positive_total,
            "near_boundary_false_acceptances": positive_total - near_boundary_rejected,
            "ambiguous_abstained": ambiguous_abstained,
            "ambiguous_tasks": positive_total,
            "ambiguous_non_abstentions": positive_total - ambiguous_abstained,
            "corrupted_rejected": corrupted_rejected,
            "corrupted_tasks": positive_total,
            "corrupted_false_acceptances": positive_total - corrupted_rejected,
            "multi_noise_rejected": multi_noise_rejected,
            "multi_noise_tasks": positive_total,
            "multi_noise_false_acceptances": positive_total - multi_noise_rejected,
            "non_polynomial": {
                family: {
                    "rejected": count,
                    "tasks": positive_total,
                    "false_acceptances": positive_total - count,
                    "one_sided_95pct_false_acceptance_upper_bound": (
                        1.0 - 0.05 ** (1.0 / positive_total)
                        if count == positive_total else None
                    ),
                }
                for family, count in non_polynomial_rejected.items()
            },
            "adversarial_rejected": adversarial_rejected,
            "adversarial_tasks": positive_total,
            "adversarial_false_acceptances": positive_total - adversarial_rejected,
            "confidence_note": (
                "Exact one-sided binomial upper bound is shown only for zero-failure "
                "non-polynomial families; it applies to each sampled family, not broad FDR."
            ),
        },
        "composition": {
            "success": composition_success,
            "tasks": positive_total,
            "accuracy": composition_success / positive_total,
            "by_depth": by_depth,
            "note": "sequential composition of independently discovered primitives; no fusion/speedup claim",
        },
        "discovery_time_seconds": {
            "median": statistics.median(discovery_times),
            "p95": sorted(discovery_times)[min(len(discovery_times) - 1, int(0.95 * len(discovery_times)))],
            "measurements": len(discovery_times),
            "note": "discovery-only timing; not a baseline comparison",
        },
        "per_seed": per_seed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(30)))
    parser.add_argument("--tasks-per-seed", type=int, default=20)
    parser.add_argument("--coefficient-bound", type=int, default=5)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run_benchmark(args.seeds, tasks_per_seed=args.tasks_per_seed,
                           coefficient_bound=args.coefficient_bound)
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
