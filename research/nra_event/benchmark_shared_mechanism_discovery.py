"""End-to-end test: discover reusable programs from I/O demonstrations.

The operator DSL is supplied. The learner receives no program labels or task
decompositions: it first synthesizes training tasks from demonstrations, then
learns recurring subprograms, and finally synthesizes held-out compositions.
"""
from __future__ import annotations

import argparse
import json
import random
from statistics import mean

from research.nra_event.program_induction import execute, synthesize
from research.nra_event.program_library import learn_library
from research.nra_event.program_library_synthesis import synthesize_with_library

MOTIFS = (
    ("reverse", "add_one"),
    ("sort", "negate"),
    ("unique", "rotate_left"),
)
TAILS = ("add_two", "keep_even", "keep_odd", "negate", "sort", "reverse")


def _inputs(seed: int, count: int = 8):
    rng = random.Random(seed)
    values = []
    while len(values) < count:
        candidate = tuple(rng.randint(-11, 11) for _ in range(rng.randint(4, 8)))
        if candidate not in values:
            values.append(candidate)
    return values


def _task_examples(program, seed: int, train_count: int = 6):
    values = _inputs(seed, train_count + 8)
    train = [(x, execute(program, x)) for x in values[:train_count]]
    held_out = [(x, execute(program, x)) for x in values[train_count:]]
    return train, held_out


def _task_grid():
    # Hold out selected motif/tail pairings while ensuring every motif and
    # every tail remains represented in the discovery corpus.
    held_pairs = {(0, 0), (0, 3), (1, 1), (1, 4), (2, 2), (2, 5)}
    training = [
        (i, j) for i in range(len(MOTIFS)) for j in range(len(TAILS))
        if (i, j) not in held_pairs
    ]
    held_out = sorted(held_pairs)
    return training, held_out


def run(seed: int = 20261217, train_examples: int = 6):
    train_pairs, held_pairs = _task_grid()
    discovered = []
    train_synthesis_examined = []
    train_synthesis_success = 0

    for index, (mi, ti) in enumerate(train_pairs):
        hidden = MOTIFS[mi] + (TAILS[ti],)
        examples, _ = _task_examples(hidden, seed + index, train_examples)
        result = synthesize(examples, max_depth=3)
        train_synthesis_examined.append(result.programs_examined)
        if result.program is not None:
            train_synthesis_success += 1
            discovered.append(result.program)

    library_result = learn_library(
        discovered, min_frequency=2, max_primitive_length=2
    )
    library = library_result.library

    baseline_solved = 0
    candidate_solved = 0
    baseline_examined = []
    candidate_examined = []
    baseline_exact = 0
    candidate_exact = 0
    heldout_details = []

    for index, (mi, ti) in enumerate(held_pairs):
        hidden = MOTIFS[mi] + (TAILS[ti],)
        examples, heldout = _task_examples(hidden, seed + 1000 + index, train_examples)

        baseline = synthesize(examples, max_depth=3)
        baseline_examined.append(baseline.programs_examined)
        if baseline.program is not None:
            baseline_solved += 1
            if all(baseline.apply(x) == y for x, y in heldout):
                baseline_exact += 1

        candidate = synthesize_with_library(examples, library, max_depth=2)
        candidate_examined.append(candidate.programs_examined)
        if candidate.program is not None:
            candidate_solved += 1
            if all(candidate.apply(x, library) == y for x, y in heldout):
                candidate_exact += 1

        heldout_details.append({
            "hidden_pair": [mi, ti],
            "baseline_program": list(baseline.program) if baseline.program is not None else None,
            "library_program": list(candidate.program) if candidate.program is not None else None,
            "baseline_examined": baseline.programs_examined,
            "library_examined": candidate.programs_examined,
            "baseline_generalizes": bool(
                baseline.program is not None
                and all(baseline.apply(x) == y for x, y in heldout)
            ),
            "library_generalizes": bool(
                candidate.program is not None
                and all(candidate.apply(x, library) == y for x, y in heldout)
            ),
        })

    return {
        "seed": seed,
        "operator_vocabulary_size": 9,
        "training_tasks": len(train_pairs),
        "heldout_compositions": len(held_pairs),
        "train_examples_per_task": train_examples,
        "training_tasks_synthesized": train_synthesis_success,
        "mean_training_search_candidates": mean(train_synthesis_examined),
        "learned_library": {k: list(v) for k, v in library.items()},
        "library_definition_operator_tokens": sum(len(v) for v in library.values()),
        "baseline": {
            "solved": baseline_solved,
            "heldout_exact": baseline_exact,
            "mean_candidates": mean(baseline_examined),
        },
        "shared_library": {
            "solved": candidate_solved,
            "heldout_exact": candidate_exact,
            "mean_candidates": mean(candidate_examined),
        },
        "heldout_details": heldout_details,
        "interpretation": (
            "The DSL is supplied to both methods. This tests I/O-to-program "
            "induction followed by cross-task subprogram reuse on held-out "
            "compositions; it is not open-ended primitive invention or a "
            "transformer comparison. Candidate counts omit neither method's "
            "search, but do not represent wall-clock or energy savings."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20261217)
    parser.add_argument("--train-examples", type=int, default=6)
    args = parser.parse_args()
    print(json.dumps(run(args.seed, args.train_examples), indent=2))
