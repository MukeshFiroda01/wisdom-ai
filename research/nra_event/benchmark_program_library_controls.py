"""Multi-seed held-out controls for reusable program-library discovery.

Positive tasks contain reusable contiguous motifs. The null tasks are generated
from independent random operator sequences. The learner sees training programs
only; compression is evaluated on held-out programs and includes the one-time
library-definition cost. This is a synthetic falsification benchmark, not a
claim about discovering primitives in natural programs.
"""
from __future__ import annotations

import argparse
import json
import random
from statistics import median
from typing import Sequence

from research.nra_event.program_library import (
    compress_program,
    expand_program,
    learn_library,
)

MOTIFS = (
    ("reverse", "add_one", "negate"),
    ("sort", "unique", "rotate_left"),
    ("keep_even", "add_two", "reverse"),
)
TAILS = ("add_two", "keep_even", "keep_odd", "negate", "sort", "reverse")
VOCABULARY = (
    "reverse", "sort", "rotate_left", "add_one", "add_two",
    "negate", "keep_even", "keep_odd", "unique",
)


def _positive_corpus(seed: int, count: int) -> list[tuple[str, ...]]:
    rng = random.Random(seed)
    return [
        MOTIFS[rng.randrange(len(MOTIFS))] + (rng.choice(TAILS),)
        for _ in range(count)
    ]


def _null_corpus(seed: int, count: int) -> list[tuple[str, ...]]:
    rng = random.Random(seed)
    programs = []
    for _ in range(count):
        length = rng.randint(3, 5)
        programs.append(tuple(rng.choice(VOCABULARY) for _ in range(length)))
    return programs



def _matched_permutation_corpus(
    programs: Sequence[Sequence[str]], seed: int
) -> list[tuple[str, ...]]:
    """Destroy within-program order while preserving each token multiset."""
    rng = random.Random(seed)
    result = []
    for program in programs:
        shuffled = list(program)
        rng.shuffle(shuffled)
        result.append(tuple(shuffled))
    return result


def _evaluate(
    training: Sequence[Sequence[str]],
    held_out: Sequence[Sequence[str]],
    *,
    min_frequency: int,
    max_primitive_length: int,
    max_primitives: int,
) -> dict:
    learned = learn_library(
        training,
        min_frequency=min_frequency,
        max_primitive_length=max_primitive_length,
        max_primitives=max_primitives,
    )
    encoded = [compress_program(program, learned.library) for program in held_out]
    decoded = [
        expand_program(program, learned.library)
        for program in encoded
    ]
    exact = decoded == [tuple(program) for program in held_out]
    raw_tokens = sum(map(len, held_out))
    encoded_tokens = sum(map(len, encoded))
    # Charge one declaration/identifier token per primitive as well as its body.
    definition_tokens = sum(len(body) + 1 for body in learned.library.values())
    total_cost = encoded_tokens + definition_tokens
    return {
        "library": {name: list(body) for name, body in learned.library.items()},
        "exact_reconstruction": exact,
        "held_out_programs": len(held_out),
        "raw_tokens": raw_tokens,
        "encoded_tokens": encoded_tokens,
        "library_definition_tokens": definition_tokens,
        "total_model_cost": total_cost,
        "net_token_savings": raw_tokens - total_cost,
        "compression_ratio": total_cost / raw_tokens if raw_tokens else 1.0,
        "no_library_baseline_cost": raw_tokens,
    }


def run(
    *,
    seeds: Sequence[int] = (101, 202, 303, 404, 505),
    train_tasks: int = 60,
    held_out_tasks: int = 40,
    min_frequency: int = 3,
    max_primitive_length: int = 3,
    max_primitives: int = 16,
) -> dict:
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty and unique")
    if train_tasks < 1 or held_out_tasks < 1:
        raise ValueError("train_tasks and held_out_tasks must be positive")

    per_seed = []
    for seed in seeds:
        positive_train = _positive_corpus(seed, train_tasks)
        positive_test = _positive_corpus(seed ^ 0x5A5A5A5A, held_out_tasks)
        null_train = _null_corpus(seed + 17, train_tasks)
        null_test = _null_corpus(seed + 0x12345, held_out_tasks)
        matched_train = _matched_permutation_corpus(positive_train, seed + 29)
        matched_test = _matched_permutation_corpus(positive_test, seed + 0x6789)
        # Preserve each task's token multiset and length in the matched control.
        assert all(sorted(a) == sorted(b) for a, b in zip(positive_train, matched_train))
        assert all(sorted(a) == sorted(b) for a, b in zip(positive_test, matched_test))
        per_seed.append({
            "seed": seed,
            "positive": _evaluate(
                positive_train, positive_test,
                min_frequency=min_frequency,
                max_primitive_length=max_primitive_length,
                max_primitives=max_primitives,
            ),
            "random_null": _evaluate(
                null_train, null_test,
                min_frequency=min_frequency,
                max_primitive_length=max_primitive_length,
                max_primitives=max_primitives,
            ),
            "matched_permutation": _evaluate(
                matched_train, matched_test,
                min_frequency=min_frequency,
                max_primitive_length=max_primitive_length,
                max_primitives=max_primitives,
            ),
        })

    summary = {}
    for condition in ("positive", "random_null", "matched_permutation"):
        rows = [row[condition] for row in per_seed]
        values = [row["net_token_savings"] for row in rows]
        center = median(values)
        summary[condition] = {
            "median_net_token_savings": center,
            "mad_net_token_savings": median(abs(value - center) for value in values),
            "median_compression_ratio": median(
                row["compression_ratio"] for row in rows
            ),
            "exact_reconstruction_all_seeds": all(
                row["exact_reconstruction"] for row in rows
            ),
            "seeds_with_positive_savings": sum(value > 0 for value in values),
            "seed_count": len(values),
        }

    return {
        "configuration": {
            "seeds": list(seeds),
            "train_tasks_per_seed": train_tasks,
            "held_out_tasks_per_seed": held_out_tasks,
            "min_frequency": min_frequency,
            "max_primitive_length": max_primitive_length,
            "max_primitives": max_primitives,
            "cost_accounting": (
                "held-out encoded tokens plus each primitive body and one "
                "declaration token; training corpus cost excluded equally "
                "from all conditions"
            ),
        },
        "summary": summary,
        "per_seed": per_seed,
        "interpretation": (
            "Evidence for this narrow hypothesis requires positive held-out "
            "savings in the motif condition and materially weaker savings in "
            "the independent random null and matched permutation control. "
            "The matched control preserves each task's operator counts and "
            "length but destroys token order. A failed separation is a "
            "negative result. Exact reconstruction is required throughout."
        ),
        "scope_warning": (
            "Synthetic token-sequence corpus only. The matched permutation "
            "control preserves per-task token frequencies and lengths. It "
            "does not establish "
            "semantic primitive discovery, execution-time speedup, or "
            "generalization to source code or natural tasks."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=[101, 202, 303, 404, 505])
    parser.add_argument("--train-tasks", type=int, default=60)
    parser.add_argument("--held-out-tasks", type=int, default=40)
    parser.add_argument("--min-frequency", type=int, default=3)
    parser.add_argument("--max-primitive-length", type=int, default=3)
    parser.add_argument("--max-primitives", type=int, default=16)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    payload = json.dumps(run(
        seeds=args.seeds,
        train_tasks=args.train_tasks,
        held_out_tasks=args.held_out_tasks,
        min_frequency=args.min_frequency,
        max_primitive_length=args.max_primitive_length,
        max_primitives=args.max_primitives,
    ), indent=2)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
