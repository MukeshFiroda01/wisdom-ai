"""Paired exhaustive-versus-sampled robust polynomial recovery benchmark."""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import time
from typing import Any

from research.nra_event.robust_polynomial_discovery import (
    DiscoveryAbstentionError,
    discover_robust_polynomial_primitive,
)
from research.nra_event.sampled_polynomial_discovery import discover_sampled_polynomial_primitive


def _wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> list[float]:
    """Return a two-sided Wilson score interval for a binomial proportion."""
    if type(successes) is not int or type(total) is not int or total < 1 or not 0 <= successes <= total:
        raise ValueError("require integer counts with 0 <= successes <= total and total >= 1")
    if type(z) not in (int, float):
        raise ValueError("z must be a finite positive number")
    try:
        z_value = float(z)
    except (OverflowError, ValueError):
        raise ValueError("z must be a finite positive number") from None
    if not math.isfinite(z_value) or z_value <= 0:
        raise ValueError("z must be a finite positive number")
    proportion = successes / total
    z2 = z_value * z_value
    if not math.isfinite(z2):
        raise ValueError("z is too large for a finite Wilson interval calculation")
    denominator = 1.0 + z2 / total
    center = (proportion + z2 / (2.0 * total)) / denominator
    half_width = (
        z_value * ((proportion * (1.0 - proportion) / total + z2 / (4.0 * total * total)) ** 0.5)
        / denominator
    )
    lower = 0.0 if successes == 0 else max(0.0, center - half_width)
    upper = 1.0 if successes == total else min(1.0, center + half_width)
    return [lower, upper]


def _seed_cluster_ratio_bootstrap_interval(
    numerators: list[int], denominators: list[int], *,
    resamples: int = 5000, seed: int = 0,
) -> list[float] | None:
    """Approximate percentile CI for a pooled ratio by resampling whole seeds.

    Returns None when the observed ratio is on a boundary (0 or 1), because
    the ordinary percentile bootstrap is degenerate there and would imply
    unjustified certainty. This is a small-cluster sensitivity estimate, not
    an exact confidence interval.
    """
    if len(numerators) != len(denominators):
        raise ValueError("numerators and denominators must have equal length")
    if len(numerators) < 2:
        return None
    if any(
        type(num) is not int or type(den) is not int
        or num < 0 or den < 0 or num > den
        for num, den in zip(numerators, denominators)
    ):
        raise ValueError("counts must be integers with 0 <= numerator <= denominator")
    if type(resamples) is not int or resamples < 100:
        raise ValueError("resamples must be an integer >= 100")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")

    total_num = sum(numerators)
    total_den = sum(denominators)
    if total_den == 0 or total_num == 0 or total_num == total_den:
        return None

    rng = random.Random(seed)
    cluster_count = len(numerators)
    ratios = []
    for _ in range(resamples):
        indices = [rng.randrange(cluster_count) for _ in range(cluster_count)]
        denominator = sum(denominators[index] for index in indices)
        if denominator:
            numerator = sum(numerators[index] for index in indices)
            ratios.append(numerator / denominator)
    if len(ratios) < 100:
        return None
    ratios.sort()

    def percentile(probability: float) -> float:
        position = probability * (len(ratios) - 1)
        lower = int(position)
        upper = min(lower + 1, len(ratios) - 1)
        fraction = position - lower
        return ratios[lower] * (1.0 - fraction) + ratios[upper] * fraction

    return [percentile(0.025), percentile(0.975)]


_T_975 = (0.0, 12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042)


def _seed_cluster_t_interval(successes_by_seed: list[int], trials_per_seed: int) -> list[float] | None:
    """95% t interval over independent seed-level rates; unavailable with one seed."""
    if type(trials_per_seed) is not int or trials_per_seed < 1:
        raise ValueError("trials_per_seed must be a positive integer")
    if any(type(value) is not int or not 0 <= value <= trials_per_seed for value in successes_by_seed):
        raise ValueError("seed-level successes must be integers within the per-seed trial count")
    if len(successes_by_seed) < 2:
        return None
    rates = [value / trials_per_seed for value in successes_by_seed]
    mean = statistics.mean(rates)
    standard_error = statistics.stdev(rates) / (len(rates) ** 0.5)
    critical = _T_975[min(len(rates) - 1, 30)]
    half_width = critical * standard_error
    return [max(0.0, mean - half_width), min(1.0, mean + half_width)]


def run_comparison(
    seeds: list[int], *, trials_per_seed: int = 20,
    observation_counts: tuple[int, ...] = (7, 9, 11),
    degree: int = 3, outlier_count: int = 2, candidate_budget: int = 64,
) -> dict[str, Any]:
    if not seeds or any(type(seed) is not int for seed in seeds) or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty, unique integers")
    positive_parameters = (trials_per_seed, degree, outlier_count, candidate_budget)
    if any(type(value) is not int or value < 1 for value in positive_parameters):
        raise ValueError("trial, degree, outlier, and candidate-budget values must be positive integers")
    if not observation_counts or any(type(n) is not int for n in observation_counts):
        raise ValueError("observation_counts must contain integers")
    if len(set(observation_counts)) != len(observation_counts):
        raise ValueError("observation_counts must be unique")
    if any(n <= degree + outlier_count for n in observation_counts):
        raise ValueError("each observation count must exceed degree + outlier count")

    output = []
    for n in observation_counts:
        stats = {
            "exhaustive": {"correct": 0, "abstentions": 0, "wrong": 0, "times": [], "seed_correct": [], "seed_wrong": []},
            "sampled": {"correct": 0, "abstentions": 0, "wrong": 0, "times": [], "seed_correct": [], "seed_wrong": []},
        }
        for seed_index, seed in enumerate(seeds):
            seed_correct = {"exhaustive": 0, "sampled": 0}
            seed_wrong = {"exhaustive": 0, "sampled": 0}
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
                # Alternate call order to reduce systematic warm-cache/order bias.
                methods = ("exhaustive", "sampled")
                if (seed_index + trial) % 2:
                    methods = tuple(reversed(methods))
                for method in methods:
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
                    except DiscoveryAbstentionError:
                        stats[method]["abstentions"] += 1
                    else:
                        if result.coefficients == expected:
                            stats[method]["correct"] += 1
                            seed_correct[method] += 1
                        else:
                            stats[method]["wrong"] += 1
                            seed_wrong[method] += 1
                    stats[method]["times"].append(time.perf_counter() - started)
            for method in stats:
                stats[method]["seed_correct"].append(seed_correct[method])
                stats[method]["seed_wrong"].append(seed_wrong[method])
        total = len(seeds) * trials_per_seed
        row: dict[str, Any] = {"observations": n, "trials": total}
        for method, values in stats.items():
            times = sorted(values["times"])
            accepted = values["correct"] + values["wrong"]
            row[method] = {
                "correct_recoveries": values["correct"],
                "abstentions": values["abstentions"],
                "wrong_acceptances": values["wrong"],
                "recovery_rate": values["correct"] / total,
                "recovery_rate_wilson_95_ci": _wilson_interval(values["correct"], total),
                "recovery_rate_seed_cluster_t_95_ci": _seed_cluster_t_interval(
                    values["seed_correct"], trials_per_seed
                ),
                "wrong_acceptance_rate": values["wrong"] / total,
                "wrong_acceptance_rate_wilson_95_ci": _wilson_interval(values["wrong"], total),
                "wrong_acceptance_rate_seed_cluster_t_95_ci": _seed_cluster_t_interval(
                    values["seed_wrong"], trials_per_seed
                ),
                "false_discovery_rate_among_acceptances": (
                    values["wrong"] / accepted if accepted else None
                ),
                "false_discovery_rate_seed_cluster_bootstrap_95_ci": (
                    _seed_cluster_ratio_bootstrap_interval(
                        values["seed_wrong"],
                        [correct + wrong for correct, wrong in zip(
                            values["seed_correct"], values["seed_wrong"]
                        )],
                    )
                ),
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
        "timing_order": "alternated per trial to reduce systematic order bias",
        "confidence_intervals": "Wilson intervals are trial-level and ignore seed clustering; additional 95% t intervals use independent seed-level recovery rates and are unavailable with fewer than two seeds",
        "results": output,
        "limitations": [
            "bounded univariate polynomial family only",
            "sampled uniqueness is only among sampled hypotheses",
            "local Python wall time is not hardware-normalized",
            "alternating order does not replace warm-up or repeated-process benchmarking",
            "Wilson intervals do not account for dependence among trials sharing a seed",
            "seed-cluster t intervals have few-cluster limitations and assume seeds are independent",
            "FDR seed-cluster percentile bootstrap is approximate, assumes independent seeds, and is unavailable at zero/one boundary rates",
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
