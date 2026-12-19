"""Compare fixed BIC ambiguity rules on identical sparse-affine task instances.

This is a sensitivity benchmark, not a claim that a BIC-margin threshold
provides formal family-wise or false-discovery-rate control. Every threshold
is evaluated on the same generated task instances, and abstentions are retained.
"""
from __future__ import annotations

import argparse
import json
from itertools import combinations
from math import comb, log, sqrt

import numpy as np

from research.nra_event.feature_identifiability import residualized_feature_information


def _wilson(successes: int, total: int) -> list[float] | None:
    if total == 0:
        return None
    z = 1.959963984540054
    p = successes / total
    denominator = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / denominator
    radius = z * sqrt(
        p * (1.0 - p) / total + z * z / (4.0 * total * total)
    ) / denominator
    return [max(0.0, center - radius), min(1.0, center + radius)]



def _seed_cluster_bootstrap_ratio(
    numerators: list[int],
    denominators: list[int],
    *,
    seed: int = 20261219,
    resamples: int = 10_000,
) -> list[float] | None:
    """Percentile interval from paired seed-cluster resampling.

    Resamples whole seeds, never individual tasks. Boundary rates are reported
    without a bootstrap interval because the empirical bootstrap is degenerate.
    """
    if (
        not numerators
        or len(numerators) != len(denominators)
        or any(type(value) is not int or value < 0 for value in numerators + denominators)
        or any(numerator > denominator for numerator, denominator in zip(numerators, denominators))
        or type(seed) is not int
        or type(resamples) is not int
        or resamples < 1_000
    ):
        raise ValueError("invalid seed-cluster bootstrap inputs")
    total_denominator = sum(denominators)
    total_numerator = sum(numerators)
    if total_denominator == 0 or total_numerator == 0 or total_numerator == total_denominator:
        return None

    rng = np.random.default_rng(seed)
    clusters = len(numerators)
    sampled = rng.integers(0, clusters, size=(resamples, clusters))
    numerator_values = np.asarray(numerators, dtype=float)[sampled].sum(axis=1)
    denominator_values = np.asarray(denominators, dtype=float)[sampled].sum(axis=1)
    valid = denominator_values > 0
    if not np.any(valid):
        return None
    ratios = numerator_values[valid] / denominator_values[valid]
    lower, upper = np.quantile(ratios, [0.025, 0.975])
    return [float(lower), float(upper)]


def _identifiability_diagnostic(
    records: list[tuple[int, list[tuple[float, tuple[int, ...]]], tuple[int, ...], list[float]]],
    threshold: float,
    *,
    seed: int = 20261219,
    resamples: int = 10_000,
) -> dict:
    """Describe residualized information in selected vs true supports.

    This is post-hoc explanatory analysis only: it never changes BIC ranking,
    acceptance, abstention, or the fixed gate thresholds.
    """
    categories: dict[str, list[float]] = {
        "correct": [],
        "wrong_accepted": [],
        "abstained": [],
    }
    per_seed: dict[int, dict[str, list[float]]] = {}
    for task_seed, candidates, truth, fractions in records:
        if not candidates:
            category = "abstained"
            selected = ()
        else:
            best_bic, selected = candidates[0]
            margin = (
                candidates[1][0] - best_bic
                if len(candidates) > 1 else float("-inf")
            )
            if margin <= threshold:
                category = "abstained"
            elif selected == truth:
                category = "correct"
            else:
                category = "wrong_accepted"
        if not selected:
            continue
        selected_information = float(np.mean([fractions[index] for index in selected]))
        true_information = float(np.mean([fractions[index] for index in truth]))
        difference = selected_information - true_information
        categories[category].append(difference)
        per_seed.setdefault(task_seed, {name: [] for name in categories})
        per_seed[task_seed][category].append(difference)

    output = {}
    rng = np.random.default_rng(seed)
    for category, values in categories.items():
        seed_means = [
            float(np.mean(rows[category]))
            for rows in per_seed.values()
            if rows[category]
        ]
        interval = None
        if len(seed_means) >= 2:
            sampled = rng.choice(
                np.asarray(seed_means), size=(resamples, len(seed_means)), replace=True
            ).mean(axis=1)
            interval = [float(np.quantile(sampled, 0.025)), float(np.quantile(sampled, 0.975))]
        output[category] = {
            "tasks": len(values),
            # The pooled mean is task-weighted. The bootstrap resamples seed
            # clusters equally, so report its matching seed-weighted estimand
            # separately instead of attaching that interval to the pooled mean.
            "mean_selected_minus_true_residual_fraction": (
                float(np.mean(values)) if values else None
            ),
            "seed_weighted_mean_selected_minus_true_residual_fraction": (
                float(np.mean(seed_means)) if seed_means else None
            ),
            "median_selected_minus_true_residual_fraction": (
                float(np.median(values)) if values else None
            ),
            "seed_cluster_bootstrap_95_for_seed_weighted_mean_difference": interval,
            "seed_clusters_with_observations": len(seed_means),
        }
    output["interpretation"] = (
        "Descriptive diagnostic only. A negative difference means the selected "
        "support has less residualized feature information than the true support. "
        "It is not a calibrated classifier, causal test, or decision rule."
    )
    return output


def _candidate_bics(x: np.ndarray, y: np.ndarray, max_features: int = 2):
    n, dimensions = x.shape
    candidates = []
    for size in range(max_features + 1):
        for support in combinations(range(dimensions), size):
            design = (
                np.column_stack((np.ones(n), x[:, support]))
                if support else np.ones((n, 1))
            )
            if n <= design.shape[1]:
                continue
            coefficients, _, rank, _ = np.linalg.lstsq(
                design, y, rcond=None
            )
            if rank != design.shape[1]:
                continue
            residual = y - design @ coefficients
            rss = max(float(residual @ residual), np.finfo(float).tiny)
            bic = n * np.log(rss / n) + design.shape[1] * np.log(n)
            candidates.append((float(bic), support))
    candidates.sort(key=lambda item: (item[0], len(item[1]), item[1]))
    return candidates


def _make_task(
    rng: np.random.Generator,
    *,
    n: int,
    support: tuple[int, ...],
    distractors: int,
    independent_fraction: float,
    correlation: float,
    noise: float,
) -> tuple[np.ndarray, np.ndarray]:
    dimensions = 8
    x = rng.normal(size=(n, dimensions))
    causal = x[:, 0].copy()
    for feature in range(dimensions - distractors, dimensions):
        x[:, feature] = (
            correlation * causal
            + np.sqrt(1.0 - correlation**2) * rng.normal(size=n)
        )
    count = int(round(n * independent_fraction))
    if count:
        rows = rng.choice(n, size=count, replace=False)
        for feature in range(dimensions - distractors, dimensions):
            x[rows, feature] = rng.normal(size=count)

    coefficients = (1.7, -0.8)
    y = np.full(n, 0.8)
    for coefficient, feature in zip(coefficients, support):
        y += coefficient * x[:, feature]
    y += rng.normal(scale=noise, size=n)
    return x, y


def _score_tasks(
    records: list[tuple[list[tuple[float, tuple[int, ...]]], tuple[int, ...]]],
    threshold: float,
) -> dict:
    correct = wrong = abstained = 0
    for candidates, truth in records:
        if len(candidates) < 2:
            abstained += 1
            continue
        best_bic, best_support = candidates[0]
        margin = candidates[1][0] - best_bic
        if margin <= threshold:
            abstained += 1
        elif best_support == truth:
            correct += 1
        else:
            wrong += 1

    total = len(records)
    accepted = correct + wrong
    return {
        "threshold": threshold,
        "tasks": total,
        "correct": correct,
        "wrong_accepted": wrong,
        "abstained": abstained,
        "coverage": accepted / total if total else None,
        "exact_correctness_all_tasks": correct / total if total else None,
        "false_discovery_fraction_among_acceptances": (
            wrong / accepted if accepted else None
        ),
        "support_recovery_wilson_95": _wilson(correct, total),
        "wrong_acceptance_wilson_95": _wilson(wrong, total),
    }


def run(
    *,
    seeds: list[int],
    tasks_per_seed: int = 30,
    train_examples: int = 180,
    noise: float = 0.2,
    correlation: float = 0.9999,
) -> dict:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be nonempty and unique")
    if tasks_per_seed < 1 or train_examples < 4 or noise < 0:
        raise ValueError("invalid task count, sample count, or noise")
    if not 0.0 <= correlation < 1.0:
        raise ValueError("correlation must be in [0, 1)")

    dimensions = 8
    model_count = sum(comb(dimensions, size) for size in range(3))
    thresholds = {
        "existing_delta_bic_2": 2.0,
        "model_count_sensitivity_2lnM": 2.0 * log(model_count),
        "conservative_sensitivity_2lnM_over_0.01": (
            2.0 * log(model_count / 0.01)
        ),
    }
    conditions = [
        (support, distractors, fraction)
        for support in ((0,), (0, 1))
        for distractors in (1, 3, 5)
        for fraction in (0.0, 0.02, 0.04)
    ]

    results = []
    for support, distractors, fraction in conditions:
        seed_records = []
        diagnostic_records = []
        for seed in seeds:
            rng = np.random.default_rng(seed)
            records = []
            for _ in range(tasks_per_seed):
                x, y = _make_task(
                    rng,
                    n=train_examples,
                    support=support,
                    distractors=distractors,
                    independent_fraction=fraction,
                    correlation=correlation,
                    noise=noise,
                )
                candidates = _candidate_bics(x, y)
                records.append((candidates, support))
                fractions = [
                    item.residual_fraction
                    for item in residualized_feature_information(x)
                ]
                diagnostic_records.append((seed, candidates, support, fractions))
            seed_records.append((seed, records))

        threshold_results = {}
        for name, threshold in thresholds.items():
            per_seed = [
                {"seed": seed, **_score_tasks(records, threshold)}
                for seed, records in seed_records
            ]
            aggregate = _score_tasks(
                [record for _, records in seed_records for record in records],
                threshold,
            )
            aggregate["seed_cluster_bootstrap_95"] = {
                "coverage": _seed_cluster_bootstrap_ratio(
                    [row["correct"] + row["wrong_accepted"] for row in per_seed],
                    [row["tasks"] for row in per_seed],
                    seed=20261219,
                ),
                "exact_correctness_all_tasks": _seed_cluster_bootstrap_ratio(
                    [row["correct"] for row in per_seed],
                    [row["tasks"] for row in per_seed],
                    seed=20261220,
                ),
                "false_discovery_fraction_among_acceptances": _seed_cluster_bootstrap_ratio(
                    [row["wrong_accepted"] for row in per_seed],
                    [row["correct"] + row["wrong_accepted"] for row in per_seed],
                    seed=20261221,
                ),
            }
            aggregate["per_seed"] = per_seed
            aggregate["identifiability_diagnostic"] = _identifiability_diagnostic(
                diagnostic_records, threshold
            )
            threshold_results[name] = aggregate

        results.append({
            "true_support": list(support),
            "support_size": len(support),
            "correlated_distractors": distractors,
            "independent_variation_fraction": fraction,
            "seed_count": len(seeds),
            "threshold_comparison": threshold_results,
        })

    return {
        "protocol": {
            "seeds": seeds,
            "tasks_per_seed_per_condition": tasks_per_seed,
            "train_examples": train_examples,
            "features": dimensions,
            "max_support_size": 2,
            "noise_std": noise,
            "correlation": correlation,
            "candidate_model_count": model_count,
            "thresholds": thresholds,
            "same_task_instances_across_thresholds": True,
        },
        "interpretation_limits": [
            "BIC-margin sensitivity thresholds are not formal FDR or family-wise error guarantees.",
            "Wilson intervals treat tasks as independent; seed clustering can make them optimistic.",
            "All task families are synthetic and share one generator.",
            "This benchmark does not establish G1 or change its acceptance criteria.",
        ],
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(20261220, 20261230)))
    parser.add_argument("--tasks-per-seed", type=int, default=30)
    parser.add_argument("--train-examples", type=int, default=180)
    parser.add_argument("--noise", type=float, default=0.2)
    parser.add_argument("--correlation", type=float, default=0.9999)
    parser.add_argument("--output", type=str)
    args = parser.parse_args()
    result = run(
        seeds=args.seeds,
        tasks_per_seed=args.tasks_per_seed,
        train_examples=args.train_examples,
        noise=args.noise,
        correlation=args.correlation,
    )
    rendered = json.dumps(result, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(rendered + "\n")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
