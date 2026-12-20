"""Benchmark hidden modular-affine generator discovery and negative controls."""
from __future__ import annotations

import argparse
import json
import random
from math import isfinite, sqrt
from time import perf_counter

from research.nra_event.affine_transform_discovery import (
    ModularAffine,
    apply_word,
    discover_generators,
    discover_modular_affine,
    discover_validated_modular_affine,
)


def _wilson_upper_bound(successes: int, trials: int, z: float = 1.96) -> float | None:
    """Two-sided 95% Wilson upper endpoint for a binomial proportion."""
    if (
        isinstance(successes, bool) or not isinstance(successes, int)
        or isinstance(trials, bool) or not isinstance(trials, int)
        or trials < 0 or successes < 0 or successes > trials
        or isinstance(z, bool) or not isinstance(z, (int, float))
        or not isfinite(z) or z <= 0
    ):
        raise ValueError("successes, trials, and z must define a valid binomial interval")
    if trials == 0:
        return None
    proportion = successes / trials
    z2 = z * z
    denominator = 1.0 + z2 / trials
    center = proportion + z2 / (2.0 * trials)
    radius = z * sqrt(
        proportion * (1.0 - proportion) / trials
        + z2 / (4.0 * trials * trials)
    )
    return min(1.0, (center + radius) / denominator)


def run(tasks: int = 100, modulus: int = 31, seed: int = 20261221) -> dict:
    if isinstance(tasks, bool) or not isinstance(tasks, int) or tasks < 1:
        raise ValueError("tasks must be a positive integer")
    if isinstance(modulus, bool) or not isinstance(modulus, int) or modulus < 6:
        raise ValueError("modulus must be an integer of at least 6 for a nonempty held-out split")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    rng = random.Random(seed)
    recovered = 0
    heldout_exact = 0
    heldout_total = 0
    rejected_non_affine = 0
    accepted_non_affine = 0
    false_accept_non_affine = 0
    structured_control_accepted = 0
    structured_control_false_accepts = 0
    validated_structured_control_accepted = 0
    validated_structured_control_false_accepts = 0
    structured_control_attempts = tasks * 4
    discovery_seconds = 0.0
    sample_size = max(4, modulus * 3 // 4)
    if sample_size >= modulus:
        raise ValueError("modulus must leave at least one held-out state")

    for _ in range(tasks):
        hidden = tuple(
            ModularAffine(rng.randrange(modulus), rng.randrange(modulus), modulus)
            for _ in range(2)
        )
        samples = []
        for transform in hidden:
            states = rng.sample(range(modulus), k=sample_size)
            samples.append([(x, transform.apply(x)) for x in states])
        start = perf_counter()
        learned = discover_generators(samples, modulus)
        discovery_seconds += perf_counter() - start
        if learned == hidden:
            recovered += 1

        # Measure held-out prediction for every non-abstaining discovery,
        # not only exact generator recoveries. Conditioning this metric on
        # learned == hidden would make it tautologically perfect and hide
        # incorrect but confidently returned models.
        if learned is not None:
            for transform, model, demos in zip(hidden, learned, samples):
                train_states = {x for x, _ in demos}
                for state in set(range(modulus)) - train_states:
                    heldout_total += 1
                    heldout_exact += model.apply(state) == transform.apply(state)
            for _ in range(20):
                word = tuple(rng.randrange(2) for _ in range(30))
                state = rng.randrange(modulus)
                heldout_total += 1
                heldout_exact += (
                    apply_word(learned, word, state)
                    == apply_word(hidden, word, state)
                )

        # Split each random permutation into training and unseen states.
        # An accepted affine fit is only a valid compact explanation if it
        # also predicts every held-out state correctly.
        permutation = list(range(modulus))
        rng.shuffle(permutation)
        train_states = set(rng.sample(range(modulus), k=sample_size))
        train = [(x, permutation[x]) for x in sorted(train_states)]
        heldout = [(x, permutation[x]) for x in range(modulus) if x not in train_states]
        candidate = discover_generators([train], modulus)
        if candidate is None:
            rejected_non_affine += 1
        else:
            accepted_non_affine += 1
            model = candidate[0]
            if any(model.apply(x) != y for x, y in heldout):
                false_accept_non_affine += 1

        # Adversarial structured controls: generate an affine rule, preserve
        # it on the training subset, then perturb at least one held-out output.
        # These are deliberately non-affine functions (not permutations) and
        # measure conditional vulnerability when a false rule fits all demos.
        for _control_index in range(4):
            # Each control gets its own independently sampled rule and split.
            # Do not count repeated perturbations of one shared training fit as
            # independent negative-control trials.
            control_rule = ModularAffine(
                rng.randrange(modulus), rng.randrange(modulus), modulus
            )
            control_train_states = set(
                rng.sample(range(modulus), k=sample_size)
            )
            remaining_states = sorted(
                set(range(modulus)) - control_train_states
            )
            validation_count = len(remaining_states) // 2
            validation_states = remaining_states[:validation_count]
            audit_states = remaining_states[validation_count:]
            structured_train = [
                (x, control_rule.apply(x))
                for x in sorted(control_train_states)
            ]
            # Validation remains consistent with the candidate. The untouched
            # audit split is independently held back and contains the known
            # deviations. This tests whether passing validation generalizes.
            structured_validation = [
                (x, control_rule.apply(x)) for x in validation_states
            ]
            structured_audit = [
                (
                    x,
                    (control_rule.apply(x) + rng.randrange(1, modulus)) % modulus,
                )
                for x in audit_states
            ]
            # Keep the fit-only result visible as a diagnostic: it should
            # accept the training-consistent control and fail its holdout.
            structured_candidate = discover_modular_affine(
                structured_train, modulus
            )
            if structured_candidate is not None:
                structured_control_accepted += 1
                if any(
                    structured_candidate.apply(x) != structured_mapping[x]
                    for x in structured_heldout
                ):
                    structured_control_false_accepts += 1
            validated_candidate = discover_validated_modular_affine(
                structured_train, structured_validation, modulus
            )
            if validated_candidate is not None:
                validated_structured_control_accepted += 1
                if any(
                    validated_candidate.apply(x) != target
                    for x, target in structured_audit
                ):
                    validated_structured_control_false_accepts += 1

    return {
        "tasks": tasks,
        "modulus": modulus,
        "generators_per_task": 2,
        "demonstration_coverage": "random 75% of states per generator",
        "recovered_generator_pairs": recovered,
        "generator_pair_recovery_rate": recovered / tasks,
        "heldout_state_and_word_tests": heldout_total,
        "heldout_state_and_word_exact": heldout_exact,
        "heldout_exact_rate": heldout_exact / heldout_total if heldout_total else None,
        "random_permutation_controls_rejected_at_fit": rejected_non_affine,
        "random_permutation_controls_accepted_at_fit": accepted_non_affine,
        "accepted_random_permutations_failing_heldout_validation": false_accept_non_affine,
        "random_permutation_control_tasks": tasks,
        "negative_control_false_discovery_rate": (
            false_accept_non_affine / accepted_non_affine
            if accepted_non_affine else None
        ),
        "negative_control_false_discoveries": false_accept_non_affine,
        "negative_control_accepted_discoveries": accepted_non_affine,
        "negative_control_fdr_wilson_95_upper": _wilson_upper_bound(
            false_accept_non_affine, accepted_non_affine
        ),
        "structured_control_definition": (
            "Affine on every training state, with each held-out output "
            "perturbed by a nonzero modular offset; non-bijective functions allowed."
        ),
        "structured_control_accepted_at_fit": structured_control_accepted,
        "structured_control_false_accepts_on_heldout": structured_control_false_accepts,
        "structured_control_conditional_false_discovery_rate": (
            structured_control_false_accepts / structured_control_accepted
            if structured_control_accepted else None
        ),
        "structured_control_conditional_fdr_wilson_95_upper": _wilson_upper_bound(
            structured_control_false_accepts, structured_control_accepted
        ),
        "validated_structured_control_attempts": structured_control_attempts,
        "validated_structured_control_accepted": validated_structured_control_accepted,
        "validated_structured_control_false_accepts": validated_structured_control_false_accepts,
        "validated_structured_control_audit_failures": validated_structured_control_false_accepts,
        "validated_structured_control_audit_trials": validated_structured_control_accepted,
        "validated_structured_control_false_acceptance_rate": (
            validated_structured_control_false_accepts / structured_control_attempts
        ),
        "validated_structured_control_false_acceptance_wilson_95_upper": _wilson_upper_bound(
            validated_structured_control_false_accepts, structured_control_attempts
        ),
        "validated_structured_control_conditional_fdr_wilson_95_upper": _wilson_upper_bound(
            validated_structured_control_false_accepts,
            validated_structured_control_accepted,
        ),
        "negative_control_sample_size_warning": (
            "The 1% G1 false-discovery threshold is not statistically "
            "established unless the confidence upper bound is <= 0.01."
        ),
        "discovery_seconds_total": discovery_seconds,
        "limitations": [
            "The affine hypothesis family and state modulus are supplied.",
            "Synthetic finite-state systems only; no noisy observations.",
            "Random permutations are split into fit and held-out states to expose overfitting.",
            "Each structured control uses disjoint training, validation, and audit states; audit deviations are adversarial and do not estimate natural-world prevalence.",
            "Structured controls allow non-bijective functions; they are distinct from permutation controls.",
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
