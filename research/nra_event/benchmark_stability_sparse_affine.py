"""Compare plain BIC acceptance with bootstrap support stability."""
from __future__ import annotations

import argparse
import json

import numpy as np

from research.nra_event.noisy_sparse_affine_discovery import (
    discover_noisy_sparse_affine_map,
)
from research.nra_event.stability_sparse_affine import (
    discover_stable_noisy_sparse_affine_map,
)


def run(tasks: int = 20, bootstraps: int = 20, seed: int = 20261217) -> dict:
    rng = np.random.default_rng(seed)
    results = []
    for correlation in (0.0, 0.9, 0.99):
        for noise in (0.02, 0.2):
            bic_correct = bic_abstain = stable_correct = stable_abstain = 0
            stability_scores = []
            for _ in range(tasks):
                x = rng.normal(size=(180, 7))
                distractor = rng.normal(size=len(x))
                x[:, 6] = correlation * x[:, 1] + np.sqrt(1-correlation**2) * distractor
                y = 0.8 + 1.7*x[:, 1] - 0.4*x[:, 5]
                y += rng.normal(scale=noise, size=len(y))
                examples = [(row, (target,)) for row, target in zip(x, y)]

                plain = discover_noisy_sparse_affine_map(examples, max_features=2)
                if plain is None:
                    bic_abstain += 1
                elif plain.outputs[0].features == (1, 5):
                    bic_correct += 1

                stable = discover_stable_noisy_sparse_affine_map(
                    examples, max_features=2,
                    bootstrap_replicates=bootstraps,
                    minimum_frequency=0.8,
                    seed=int(rng.integers(0, 2**31-1)),
                )
                if stable.support_frequencies:
                    stability_scores.append(stable.support_frequencies[0][1])
                if not stable.accepted:
                    stable_abstain += 1
                elif stable.model and stable.model.outputs[0].features == (1, 5):
                    stable_correct += 1

            results.append({
                "correlation": correlation,
                "noise_std": noise,
                "tasks": tasks,
                "bic_correct_support": bic_correct,
                "bic_abstentions": bic_abstain,
                "stability_correct_support": stable_correct,
                "stability_abstentions": stable_abstain,
                "mean_selected_support_frequency": (
                    float(np.mean(stability_scores)) if stability_scores else None
                ),
            })
    return {
        "seed": seed,
        "bootstrap_replicates": bootstraps,
        "minimum_frequency": 0.8,
        "results": results,
        "caveat": "Synthetic linear systems only; stability is not causal identification.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=20)
    parser.add_argument("--bootstraps", type=int, default=20)
    parser.add_argument("--seed", type=int, default=20261217)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.bootstraps, args.seed), indent=2))
