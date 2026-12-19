"""Paired exhaustive-versus-sampled robust polynomial recovery benchmark."""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from typing import Any

from research.nra_event.robust_polynomial_discovery import discover_robust_polynomial_primitive
from research.nra_event.sampled_polynomial_discovery import discover_sampled_polynomial_primitive


def run_comparison(
    seeds: list[int], *, trials_per_seed: int = 20,
    observation_counts: tuple[int, ...] = (7, 9, 11),
    degree: int = 3, outlier_count: int = 2, candidate_budget: int = 64,
) -> dict[str, Any]:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty and unique")
    if trials_per_seed < 1 or degree < 1 or outlier_count < 1 or candidate_budget < 1:
        raise ValueError("trial, degree, outlier, and candidate-budget values must be positive")
    if any(n <= degree + outlier_count for n in observation_counts):
        raise ValueError("each observation count must exceed degree + outlier count")

    output = []
    for n in observation_counts:
        stats = {
            "exhaustive": {"correct": 0, "abstentions": 0, "wrong": 0, "times": []},
            "sampled": {"correct": 0, "abstentions": 0, "wrong": 0, "times": []},
        }
        for seed in seeds:
            rng = random.Random((seed << 16) + n)
            for trial in range(trials_per_seed):
                coefficients = [rng.randint(-3, 3) for _ in range(degree + 1)]
                if coefficients[-1] == 0:
                    coefficients[-1] = 1
                xs = rng.sample(range(-15, 16), n)
                rows = [
                    (x, sum(c * x**power for power, c in enumerate(coefficients)))
                    for x in xs
                ]
                for index in rng.sample(range(n), outlier_count):
                    x, y = rows[index]
                    rows[index] = (x, y + rng.choice((-7, -5, 5, 7)))
                expected = tuple(coefficients)
                for method in ("exhaustive", "sampled"):
                    started = time.perf_counter()
                    try:
                        if method == "exhaustive":
                            result = discover_robust_polynomial_primitive(
                                tuple(rows), max_degree=degree,
                                coefficient_bound=100_000, tolerance=1,
                                min_inliers=n - outlier_count,
                            )
                        else:
                            result = discover_sampled_polynomial_primitive(
                                tuple(rows), max_degree=degree,
                                coefficient_bound=100_000, tolerance=1,
                                min_inliers=n - outlier_count,
                                candidate_budget=candidate_budget,
                                seed=(seed * 1_000_003 + trial * 97 + n),
                            )
                    except ValueError:
                        stats[method]["abstentions"] += 1
                    else:
                        if result.coefficients == expected:
                            stats[method]["correct"] += 1
                        else:
                            stats[method]["wrong"] += 1
                    stats[method]["times"].append(time.perf_counter() - started)
        total = len(seeds) * trials_per_seed
        row: dict[str, Any] = {"observations": n, "trials": total}
        for method, values in stats.items():
            times = sorted(values["times"])
            row[method] = {
                "correct_recoveries": values["correct"],
                "abstentions": values["abstentions"],
                "wrong_acceptances": values["wrong"],
                "recovery_rate": values["correct"] / total,
                "median_seconds": statistics.median(times),
                "p95_seconds": times[max(0, (95 * len(times) + 99) // 100 - 1)],
            }
        row["sampled_candidate_budget"] = min(candidate_budget, _choose(n, degree + 1))
        row["exhaustive_candidate_subsets"] = _choose(n, degree + 1)
        output.append(row)
    return {
        "benchmark": "paired_exhaustive_vs_sampled_polynomial_recovery",
        "scope": "synthetic integer polynomials with injected gross outliers",
        "degree": degree,
        "outlier_count": outlier_count,
        "candidate_budget": candidate_budget,
        "seeds": seeds,
        "trials_per_seed": trials_per_seed,
        "results": output,
        "limitations": [
            "bounded univariate polynomial family only",
            "sampled uniqueness is only among sampled hypotheses",
            "local Python wall time is not hardware-normalized",
        ],
    }


def _choose(n: int, k: int) -> int:
    result = 1
    for value in range(1, k + 1):
        result = result * (n - value + 1) // value
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(10)))
    parser.add_argument("--trials-per-seed", type=int, default=20)
    parser.add_argument("--candidate-budget", type=int, default=64)
    parser.add_argument("--output")
    args = parser.parse_args()
    result = run_comparison(
        args.seeds, trials_per_seed=args.trials_per_seed,
        candidate_budget=args.candidate_budget,
    )
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(rendered + "\n")
    print(rendered)


if __name__ == "__main__":
    main()
