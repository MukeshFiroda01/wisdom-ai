"""Benchmark behavior-first affine primitive discovery on held-out values."""
from __future__ import annotations

import argparse
import json
from fractions import Fraction

from research.nra_event.behavioral_primitives import (\n    discover_affine_primitive,\n    discover_piecewise_affine_primitive,\n)


def run(tasks: int = 100, train_values: int = 6) -> dict[str, object]:
    if tasks < 1 or train_values < 2:
        raise ValueError("tasks must be positive and train_values at least 2")
    exact = 0
    heldout = 0
    for task in range(tasks):
        slope = Fraction((task % 7) - 3, (task % 3) + 1)
        intercept = (task % 11) - 5
        xs = list(range(-train_values // 2, train_values // 2))
        examples = [
            ([x], [int(slope * x + intercept)])
            for x in xs
            if (slope * x + intercept).denominator == 1
        ]
        primitive = discover_affine_primitive(examples)
        if primitive is None or primitive.slope != slope or primitive.intercept != intercept:
            continue
        exact += 1
        for x in range(17, 27):
            expected = slope * x + intercept
            if expected.denominator == 1:
                heldout += primitive.apply([x])[0] == expected.numerator
    return {
        "tasks": tasks,
        "train_value_range": train_values,
        "exact_parameter_recovery": exact,
        "parameter_recovery_rate": exact / tasks,
        "heldout_integer_predictions_correct": heldout,
        "heldout_cases": exact * 10,
        "scope": "synthetic scalar affine family only; no runtime or generalization claim beyond this family",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--train-values", type=int, default=6)
    args = parser.parse_args()
    print(json.dumps(run(args.tasks, args.train_values), indent=2))


if __name__ == "__main__":
    main()
