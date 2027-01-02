"""Finite-demonstration smoke test for the pinned external shack/synth baseline.

This is an adapter compatibility check, not a G2 benchmark. It gives the
baseline only finite I/O examples; the closed-form increment function is
never supplied as a synthesis postcondition.
"""
from __future__ import annotations

import argparse
import json
import platform
import resource
import time
from pathlib import Path

UPSTREAM_COMMIT = "556b529433d0f4b73c9cd5c05671528fa48458ed"
TRAIN = ((-5, -4), (-3, -2), (-1, 0), (0, 1), (1, 2), (2, 3), (4, 5), (7, 8))
HELDOUT = ((-100, -99), (-17, -16), (-6, -5), (3, 4), (8, 9), (31, 32), (256, 257))


def _validate_disjoint_split(
    train: tuple[tuple[int, int], ...],
    heldout: tuple[tuple[int, int], ...],
) -> None:
    """Reject duplicate inputs and any training/held-out input overlap."""
    train_inputs = [input_value for input_value, _ in train]
    heldout_inputs = [input_value for input_value, _ in heldout]
    if len(set(train_inputs)) != len(train_inputs):
        raise ValueError("training demonstration inputs must be unique")
    if len(set(heldout_inputs)) != len(heldout_inputs):
        raise ValueError("held-out demonstration inputs must be unique")
    overlap = set(train_inputs) & set(heldout_inputs)
    if overlap:
        raise ValueError(f"training and held-out inputs overlap: {sorted(overlap)}")


def _constraints(rows: tuple[tuple[int, int], ...], x, y, name: str):
    """Encode each demonstration as its own sample-specific constraint."""
    from synth.spec import Spec

    return [
        Spec(
            name=name,
            phi=(y == IntVal(output)),
            outputs=(y,),
            inputs=(x,),
            precond=(x == IntVal(input_value)),
        )
        for input_value, output in rows
    ]


def run() -> dict:
    _validate_disjoint_split(TRAIN, HELDOUT)
    from z3 import Int, IntSort, IntVal
    from synth.oplib import I
    from synth.spec import Problem, synth_func_from_ops
    from synth.synth_n import LenCegis

    x, y = Int("demo_x"), Int("demo_y")
    function_name = "demo_increment"
    constraints = _constraints(TRAIN, x, y, function_name)
    grammar = [I.add]
    function = synth_func_from_ops(
        in_types=[IntSort()],
        out_types=[IntSort()],
        ops=grammar,
        const_map={IntVal(1): None},
        max_const=1,
    )
    problem = Problem(
        constraints=constraints,
        funcs={function_name: function},
        name="finite_demonstration_increment_smoke",
    )

    rss_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    wall_start = time.perf_counter_ns()
    cpu_start = time.process_time_ns()
    programs, solver_stats = LenCegis(size_range=(0, 8)).synth_prgs(problem)
    synthesis_wall_ns = time.perf_counter_ns() - wall_start
    synthesis_cpu_ns = time.process_time_ns() - cpu_start
    rss_after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    rss_scale = 1 if platform.system() == "Darwin" else 1024

    if programs is None:
        return {
            "status": "no_program",
            "training_examples": len(TRAIN),
            "heldout_examples": len(HELDOUT),
            "synthesis_wall_ns": synthesis_wall_ns,
            "synthesis_cpu_ns": synthesis_cpu_ns,
            "process_peak_rss_bytes": max(rss_before, rss_after) * rss_scale,
            "upstream_commit": UPSTREAM_COMMIT,
        }

    heldout_results = []
    verification_wall_start = time.perf_counter_ns()
    for input_value, expected in HELDOUT:
        constraint = _constraints(((input_value, expected),), x, y, function_name)[0]
        counterexample, verification_stats = constraint.verify(programs)
        heldout_results.append({
            "input": input_value,
            "expected": expected,
            "verified": counterexample is None,
            "verifier_result": verification_stats.get("verif_result"),
        })
    verification_wall_ns = time.perf_counter_ns() - verification_wall_start
    correct = sum(row["verified"] for row in heldout_results)
    return {
        "status": "success" if correct == len(HELDOUT) else "heldout_failure",
        "benchmark_scope": "single_task_adapter_smoke_only",
        "training_examples": len(TRAIN),
        "heldout_examples": len(HELDOUT),
        "heldout_verified": correct,
        "heldout_exact_accuracy": correct / len(HELDOUT),
        "synthesized_program": programs[function_name].to_string(sep=" "),
        "synthesis_wall_ns": synthesis_wall_ns,
        "synthesis_cpu_ns": synthesis_cpu_ns,
        "verification_wall_ns": verification_wall_ns,
        "process_peak_rss_bytes": max(rss_before, rss_after) * rss_scale,
        "solver_stats_repr": repr(solver_stats),
        "heldout": heldout_results,
        "upstream_commit": UPSTREAM_COMMIT,
        "scope_warning": (
            "Finite demonstrations only; one increment task; no PSB2 data; "
            "not an unseen-task-family benchmark and not a G2 result."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["status"] == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
