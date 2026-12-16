"""Evaluate whether a learned primitive library compresses unseen programs."""
from __future__ import annotations

import argparse
import json
import random
from statistics import mean

from research.nra_event.program_library import compress_program, expand_program, learn_library

MOTIFS = (
    ("reverse", "add_one"),
    ("sort", "negate"),
    ("unique", "rotate_left"),
)
TAILS = ("add_two", "keep_even", "keep_odd", "negate", "sort", "reverse")


def make_programs(seed: int, count: int):
    rng = random.Random(seed)
    programs = []
    for _ in range(count):
        motif = MOTIFS[rng.randrange(len(MOTIFS))]
        tail = rng.choice(TAILS)
        programs.append(motif + (tail,))
    return programs


def run(seed: int = 23, train_tasks: int = 60, held_out_tasks: int = 40):
    train = make_programs(seed, train_tasks)
    held_out = make_programs(seed + 1, held_out_tasks)
    learned = learn_library(train, min_frequency=3, max_primitive_length=3)
    encoded = [compress_program(program, learned.library) for program in held_out]
    decoded = [
        expand_program(program, learned.library)
        for program in encoded
    ]
    assert decoded == held_out

    raw_tokens = sum(map(len, held_out))
    encoded_tokens = sum(map(len, encoded))
    library_definition_tokens = sum(map(len, learned.library.values()))
    total_model_cost = encoded_tokens + library_definition_tokens
    return {
        "seed": seed,
        "train_programs": train_tasks,
        "held_out_programs": held_out_tasks,
        "learned_library": {k: list(v) for k, v in learned.library.items()},
        "held_out_exact_reconstruction": decoded == held_out,
        "held_out_raw_tokens": raw_tokens,
        "held_out_encoded_tokens": encoded_tokens,
        "library_definition_tokens": library_definition_tokens,
        "held_out_total_tokens_including_library": total_model_cost,
        "held_out_net_token_savings": raw_tokens - total_model_cost,
        "held_out_compression_ratio": (
            total_model_cost / raw_tokens if raw_tokens else 1.0
        ),
        "warning": (
            "Synthetic compositional corpus with deliberately recurring motifs; "
            "not evidence of discovering useful primitives in natural tasks."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=23)
    parser.add_argument("--train-tasks", type=int, default=60)
    parser.add_argument("--held-out-tasks", type=int, default=40)
    args = parser.parse_args()
    print(json.dumps(run(args.seed, args.train_tasks, args.held_out_tasks), indent=2))
