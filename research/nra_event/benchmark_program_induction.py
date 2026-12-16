"""Small reproducible benchmark for example-to-program synthesis."""
from __future__ import annotations

import argparse
import json
import random
from statistics import mean

from research.nra_event.program_induction import OPERATORS, execute, synthesize


def make_cases(seed: int, count: int, train_count: int):
    rng = random.Random(seed)
    names = tuple(OPERATORS)
    cases = []
    for _ in range(count):
        depth = rng.choice((1, 2, 3))
        hidden = tuple(rng.choice(names) for _ in range(depth))
        inputs = []
        while len(inputs) < train_count + 20:
            size = rng.randint(3, 8)
            x = tuple(rng.randint(-9, 9) for _ in range(size))
            if x not in inputs:
                inputs.append(x)
        examples = [(x, execute(hidden, x)) for x in inputs[:train_count]]
        held_out = [(x, execute(hidden, x)) for x in inputs[train_count:]]
        cases.append((hidden, examples, held_out))
    return cases


def run(seed: int = 17, count: int = 100, train_count: int = 6):
    cases = make_cases(seed, count, train_count)
    solved = 0
    generalized = 0
    examined = []
    elapsed = []
    depth_histogram = {}
    for hidden, examples, held_out in cases:
        result = synthesize(examples, max_depth=3)
        examined.append(result.programs_examined)
        elapsed.append(result.elapsed_ms)
        if result.program is None:
            continue
        solved += 1
        depth_histogram[len(result.program)] = depth_histogram.get(len(result.program), 0) + 1
        if all(result.apply(x) == y for x, y in held_out):
            generalized += 1
    return {
        "seed": seed,
        "tasks": count,
        "train_examples_per_task": train_count,
        "operator_count": len(OPERATORS),
        "max_program_depth": 3,
        "synthesized": solved,
        "held_out_generalization": generalized,
        "synthesis_rate": solved / count,
        "generalization_rate_all_tasks": generalized / count,
        "generalization_rate_synthesized": generalized / solved if solved else 0.0,
        "mean_programs_examined": mean(examined),
        "mean_synthesis_ms": mean(elapsed),
        "program_depth_histogram": depth_histogram,
        "warning": "Synthetic DSL benchmark; no perception, noisy data, learning of primitives, or strong neural baseline.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--train-examples", type=int, default=6)
    args = parser.parse_args()
    print(json.dumps(run(args.seed, args.tasks, args.train_examples), indent=2))
