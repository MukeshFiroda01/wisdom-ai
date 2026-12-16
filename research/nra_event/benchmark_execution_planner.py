"""Held-out evaluation of a calibrated activation-backend selector."""
from __future__ import annotations

import argparse
import json
import statistics

from research.nra_event.benchmark_activation_native import run_case
from research.nra_event.execution_planner import LatencyModel, Workload, select_backend


def _costs(result: dict) -> dict[str, float]:
    values = result["update_ms"]
    return {
        "numba_native_sparse_delta": values["numba_native_sparse_delta"],
        "numba_native_full_output": values["numba_native_full_output"],
        "numpy_dense_blas": values["numpy_dense_blas"],
        "scipy_csr": values["scipy_csr"],
    }


def _summary(ratios: list[float]) -> dict[str, float]:
    return {
        "mean_regret_ratio": round(statistics.mean(ratios), 4),
        "median_regret_ratio": round(statistics.median(ratios), 4),
        "worst_regret_ratio": round(max(ratios), 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-sizes", nargs="+", type=int, default=[256, 1024])
    parser.add_argument("--test-sizes", nargs="+", type=int, default=[4096])
    parser.add_argument("--degrees", nargs="+", type=int, default=[4, 16])
    parser.add_argument("--active-fractions", nargs="+", type=float, default=[0.01, 0.25])
    parser.add_argument("--changed-fractions", nargs="+", type=float, default=[0.01, 0.05, 0.2, 0.5])
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--memory-budget-mb", type=float, default=64.0)
    args = parser.parse_args()

    calibration = []
    for n in args.train_sizes:
        for degree in args.degrees:
            for active in args.active_fractions:
                for changed in args.changed_fractions:
                    result = run_case(n, degree, active, changed, args.repeats, 91)
                    calibration.append((
                        Workload(n, degree, active, changed), _costs(result)
                    ))
    model = LatencyModel.fit(calibration)

    evaluated = []
    for n in args.test_sizes:
        for degree in args.degrees:
            for active in args.active_fractions:
                for changed in args.changed_fractions:
                    result = run_case(n, degree, active, changed, args.repeats, 191)
                    workload = Workload(n, degree, active, changed)
                    actual = _costs(result)
                    chosen, predicted = select_backend(
                        model, workload, int(args.memory_budget_mb * 1024 * 1024)
                    )
                    best = min(actual, key=actual.get)
                    best_ms = actual[best]
                    evaluated.append({
                        "nodes": n, "degree": degree, "active_fraction": active,
                        "changed_fraction": changed, "chosen": chosen,
                        "actual_best": best, "chosen_ms": actual[chosen],
                        "oracle_ms": best_ms,
                        "regret_ratio": actual[chosen] / best_ms,
                        "predicted_ms": predicted,
                        "actual_ms": actual,
                        "exact_output_equivalence": result["exact_output_equivalence"],
                    })

    ratios = [row["regret_ratio"] for row in evaluated]
    fixed_baselines = {}
    for backend in _costs({ "update_ms": {
        "numba_native_sparse_delta": 1.0,
        "numba_native_full_output": 1.0,
        "numpy_dense_blas": 1.0,
        "scipy_csr": 1.0,
    }}):
        fixed_baselines[backend] = _summary([
            row["actual_ms"][backend] / row["oracle_ms"] for row in evaluated
        ])

    chosen_counts = {}
    for row in evaluated:
        chosen_counts[row["chosen"]] = chosen_counts.get(row["chosen"], 0) + 1

    print(json.dumps({
        "training_cases": len(calibration),
        "held_out_cases": len(evaluated),
        "planner": _summary(ratios),
        "fixed_backend_baselines": fixed_baselines,
        "selected_backend_counts": chosen_counts,
        "memory_budget_mb": args.memory_budget_mb,
        "cases": evaluated,
        "limitations": [
            "Synthetic fixed-topology activation graph.",
            "Train/test split holds out graph size but uses same generator family.",
            "Only update latency is optimized; backend build costs are excluded.",
            "Memory estimates are numeric payload estimates, not process RSS.",
            "No energy, concurrency, or end-to-end WISDOM workload is measured.",
            "Three timing repeats on shared CI hardware are noisy.",
        ],
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
