"""Seeded scaling and recovery controls for robust polynomial discovery."""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from typing import Any

from research.nra_event.robust_polynomial_discovery import (
    discover_robust_polynomial_primitive,
)


def run_robust_benchmark(
    seeds: list[int], *, trials_per_seed: int = 20,
    observation_counts: tuple[int, ...] = (7, 9, 11),
    degree: int = 3, outlier_count: int = 2,
) -> dict[str, Any]:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty and unique")
    if trials_per_seed < 1 or degree < 1 or outlier_count < 1:
        raise ValueError("trials, degree, and outlier count must be positive")
    if any(n <= degree + outlier_count for n in observation_counts):
        raise ValueError("each observation count must exceed degree + outlier count")

    rows_out = []
    for n in observation_counts:
        successes = 0
        abstentions = 0
        wrong = 0
        timings = []
        candidate_trials = len(seeds) * trials_per_seed
        for seed in seeds:
            rng = random.Random((seed << 16) + n)
            for _ in range(trials_per_seed):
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
                started = time.perf_counter()
                try:
                    result = discover_robust_polynomial_primitive(
                        tuple(rows), max_degree=degree,
                        coefficient_bound=100_000, tolerance=1,
                        min_inliers=n - outlier_count,
                    )
                except ValueError:
                    abstentions += 1
                else:
                    if result.coefficients == tuple(
                        coefficients[:len(result.coefficients)]
                    ) and len(result.coefficients) == len(coefficients):
                        successes += 1
                    else:
                        wrong += 1
                timings.append(time.perf_counter() - started)
        rows_out.append({
            "observations": n,
            "trials": candidate_trials,
            "correct_recoveries": successes,
            "abstentions": abstentions,
            "wrong_acceptances": wrong,
            "recovery_rate": successes / candidate_trials,
            "median_seconds": statistics.median(timings),
            "p95_seconds": sorted(timings)[min(len(timings) - 1, max(0, __import__("math").ceil(.95 * len(timings)) - 1))],
            "candidate_subsets_per_trial": _choose(n, degree + 1),
        })
    return {
        "benchmark": "robust_polynomial_recovery_scaling",
        "scope": "synthetic integer polynomials with injected gross outliers",
        "degree": degree,
        "outlier_count": outlier_count,
        "seeds": seeds,
        "trials_per_seed": trials_per_seed,
        "results": rows_out,
        "limitations": [
            "bounded univariate polynomial family only",
            "candidate enumeration is combinatorial",
            "timings are local Python wall time, not a hardware-normalized comparison",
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
    parser.add_argument("--output")
    args = parser.parse_args()
    result = run_robust_benchmark(args.seeds, trials_per_seed=args.trials_per_seed)
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(rendered + "\\n")
    print(rendered)


if __name__ == "__main__":
    main()
