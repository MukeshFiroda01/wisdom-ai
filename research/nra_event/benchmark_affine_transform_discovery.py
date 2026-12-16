"""Benchmark hidden modular-affine generator discovery and negative controls."""
from __future__ import annotations

import argparse
import json
import random
from time import perf_counter

from research.nra_event.affine_transform_discovery import (
    ModularAffine,
    apply_word,
    discover_generators,
)


def run(tasks: int = 100, modulus: int = 31, seed: int = 20261221) -> dict:
    rng = random.Random(seed)
    recovered = 0
    heldout_exact = 0
    heldout_total = 0
    rejected_non_affine = 0
    discovery_seconds = 0.0
    for _ in range(tasks):
        hidden = tuple(
            ModularAffine(rng.randrange(modulus), rng.randrange(modulus), modulus)
            for _ in range(2)
        )
        samples = []
        for transform in hidden:
            states = rng.sample(range(modulus), k=max(4, modulus * 3 // 4))
            samples.append([(x, transform.apply(x)) for x in states])
        start = perf_counter()
        learned = discover_generators(samples, modulus)
        discovery_seconds += perf_counter() - start
        if learned == hidden:
            recovered += 1
            for _ in range(20):
                word = tuple(rng.randrange(2) for _ in range(30))
                state = rng.randrange(modulus)
                heldout_total += 1
                heldout_exact += (
                    apply_word(learned, word, state)
                    == apply_word(hidden, word, state)
                )

        # A random permutation is a negative control. It is only counted as
        # rejected if the affine learner abstains; accidental affine maps are
        # valid compact representations and must not be labelled failures.
        permutation = list(range(modulus))
        rng.shuffle(permutation)
        non_affine_samples = list(enumerate(permutation))
        non_affine_samples = non_affine_samples[:max(4, modulus * 3 // 4)]
        if discover_generators([non_affine_samples], modulus) is None:
            rejected_non_affine += 1

    return {
        "tasks": tasks,
        "modulus": modulus,
        "generators_per_task": 2,
        "demonstration_coverage": "random 75% of states per generator",
        "recovered_generator_pairs": recovered,
        "generator_pair_recovery_rate": recovered / tasks,
        "heldout_word_tests": heldout_total,
        "heldout_word_exact": heldout_exact,
        "heldout_word_exact_rate": heldout_exact / heldout_total if heldout_total else None,
        "random_permutation_controls_rejected": rejected_non_affine,
        "random_permutation_control_tasks": tasks,
        "discovery_seconds_total": discovery_seconds,
        "limitations": [
            "The affine hypothesis family and state modulus are supplied.",
            "Synthetic finite-state systems only; no noisy observations.",
            "A random permutation may itself be affine and is correctly accepted.",
            "No comparison with transformers or general-purpose neural models.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--modulus", type=int, default=31)
    parser.add_argument("--seed", type=int, default=20261221)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.modulus, args.seed), indent=2))
