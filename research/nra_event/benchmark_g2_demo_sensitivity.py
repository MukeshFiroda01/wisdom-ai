"""Exploratory G2 sensitivity: does more supervision recover shared motifs?

This is a separate sensitivity study. It does not replace the frozen
six-demonstration primary audit or change the G2 acceptance floor.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from research.nra_event.benchmark_g2_unseen_compositions import (
    MOTIFS,
    run_seed,
)

DEFAULT_SEEDS = tuple(range(20270101, 20270111))
DEMONSTRATION_COUNTS = (6, 12, 24)
BOOTSTRAP_REPLICATES = 5000


def _mean_ci(values, seed, replicates):
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(values), size=(replicates, len(values)))
    means = values[indices].mean(axis=1)
    low, high = np.quantile(means, [0.025, 0.975])
    return [float(low), float(high)]


def summarize_training_identifiability(rows):
    if not rows:
        raise ValueError("at least one seed diagnostic is required")
    task_count = rows[0]["training_tasks"]
    if task_count < 1 or any(row["training_tasks"] != task_count for row in rows):
        raise ValueError("training task counts must be positive and consistent")
    keys = (
        "exact_true_program_present_in_candidate_set",
        "true_motif_prefix_present_in_candidate_set",
        "true_motif_prefix_selected",
        "exact_true_program_selected",
    )
    result = {}
    output_names = (
        "mean_exact_true_program_candidate_rate",
        "mean_true_motif_candidate_rate",
        "mean_true_motif_selection_rate",
        "mean_exact_true_program_selection_rate",
    )
    for key, output_name in zip(keys, output_names):
        rates = [row[key] / task_count for row in rows]
        result[output_name] = float(np.mean(rates))
    result["mean_exact_fit_candidates_per_training_task"] = float(np.mean([
        row["mean_exact_fit_candidates_per_training_task"] for row in rows
    ]))
    return result


def summarize_condition(rows, train_examples, bootstrap_replicates):
    true_motifs = set(MOTIFS)
    recalls = []
    precisions = []
    library_rates = []
    baseline_rates = []
    motif_counts = []
    for row in rows:
        learned = {tuple(body) for body in row["learned_library"].values()}
        true_positive = len(learned & true_motifs)
        recalls.append(true_positive / len(true_motifs))
        precisions.append(true_positive / len(learned) if learned else 0.0)
        library_rates.append(row["shared_library"]["exact_rate"])
        baseline_rates.append(row["baseline"]["exact_rate"])
        motif_counts.append(row["learned_motif_count"])

    delta = np.asarray(library_rates) - np.asarray(baseline_rates)
    diagnostics = [row["training_identifiability"] for row in rows]
    return {
        "training_demonstrations_per_task": train_examples,
        **summarize_training_identifiability(diagnostics),
        "independent_seeds": len(rows),
        "heldout_programs_per_seed": rows[0]["heldout_unique_programs"],
        "mean_exact_heldout_rate_library": float(np.mean(library_rates)),
        "library_exact_rate_seed_bootstrap_95_ci": _mean_ci(
            library_rates, 20261224 + train_examples, bootstrap_replicates
        ),
        "mean_exact_heldout_rate_bfs": float(np.mean(baseline_rates)),
        "bfs_exact_rate_seed_bootstrap_95_ci": _mean_ci(
            baseline_rates, 20261324 + train_examples, bootstrap_replicates
        ),
        "library_minus_bfs_mean": float(delta.mean()),
        "paired_delta_seed_bootstrap_95_ci": _mean_ci(
            delta, 20261424 + train_examples, bootstrap_replicates
        ),
        "mean_exact_motif_recall": float(np.mean(recalls)),
        "motif_recall_seed_bootstrap_95_ci": _mean_ci(
            recalls, 20261524 + train_examples, bootstrap_replicates
        ),
        "mean_exact_motif_precision": float(np.mean(precisions)),
        "mean_learned_motif_count": float(np.mean(motif_counts)),
        "per_seed": [
            {
                "seed": row["seed"],
                "learned_motif_count": row["learned_motif_count"],
                "exact_motif_recall": recalls[index],
                "exact_motif_precision": precisions[index],
                "library_exact_rate": library_rates[index],
                "bfs_exact_rate": baseline_rates[index],
            }
            for index, row in enumerate(rows)
        ],
    }


def run(seeds=DEFAULT_SEEDS, demonstration_counts=DEMONSTRATION_COUNTS,
        bootstrap_replicates=BOOTSTRAP_REPLICATES):
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("at least two unique seeds are required")
    if any(count < 6 for count in demonstration_counts):
        raise ValueError("demonstration counts must be at least six")
    if len(set(demonstration_counts)) != len(demonstration_counts):
        raise ValueError("demonstration counts must be unique")
    if bootstrap_replicates < 1000:
        raise ValueError("at least 1000 bootstrap replicates are required")

    conditions = {}
    for count in demonstration_counts:
        rows = [run_seed(seed, train_examples=count, heldout_examples=8) for seed in seeds]
        conditions[str(count)] = summarize_condition(rows, count, bootstrap_replicates)
    return {
        "protocol": {
            "purpose": "exploratory sensitivity only; frozen primary G2 audit remains six demonstrations",
            "seeds": list(seeds),
            "demonstration_counts": list(demonstration_counts),
            "heldout_examples_per_program": 8,
            "heldout_programs_per_seed": 204,
            "dsl_operator_count": 9,
            "heldout_depth": 3,
            "bootstrap_unit": "independent seed",
            "bootstrap_replicates": bootstrap_replicates,
            "exact_motif_recovery": "learned library body must exactly equal one of the 34 generating two-operator motifs",
            "no_acceptance_threshold_change": True,
        },
        "conditions": conditions,
        "interpretation": (
            "A higher demonstration count can diagnose ambiguity in program induction, "
            "but cannot replace the frozen six-demonstration primary benchmark. "
            "Exact motif recall is a structural diagnostic; held-out task accuracy remains "
            "the primary G2 outcome."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--demonstrations", type=int, nargs="+", default=list(DEMONSTRATION_COUNTS))
    parser.add_argument("--bootstrap-replicates", type=int, default=BOOTSTRAP_REPLICATES)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = run(args.seeds, args.demonstrations, args.bootstrap_replicates)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\\n", encoding="utf-8")
