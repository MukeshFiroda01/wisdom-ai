"""Aggregate per-seed version-space benchmark JSON files with seed-level CIs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean, stdev

T_975 = {
    2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571,
    7: 2.447, 8: 2.365, 9: 2.306, 10: 2.262, 11: 2.228,
    12: 2.201, 13: 2.179, 14: 2.160, 15: 2.145, 16: 2.131,
    17: 2.120, 18: 2.110, 19: 2.101, 20: 2.093,
    21: 2.086, 22: 2.080, 23: 2.074, 24: 2.069, 25: 2.064,
    26: 2.060, 27: 2.056, 28: 2.052, 29: 2.048, 30: 2.045,
}


def interval(values: list[float]) -> dict[str, float | None]:
    center = mean(values)
    if len(values) < 2:
        return {"mean": center, "ci95_low": None, "ci95_high": None}
    if len(values) not in T_975:
        raise ValueError(
            f"Student-t critical value unavailable for n={len(values)}; "
            "extend T_975 rather than silently substituting a normal approximation"
        )
    critical = T_975[len(values)]
    half = critical * stdev(values) / (len(values) ** 0.5)
    return {"mean": center, "ci95_low": center - half, "ci95_high": center + half}


def aggregate(paths: list[Path]) -> dict:
    docs = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(paths)]
    if not docs:
        raise ValueError("no per-seed benchmark files found")
    alias_counts = {doc.get("redundant_aliases", 0) for doc in docs}
    if len(alias_counts) != 1:
        raise ValueError("cannot aggregate different redundant-alias conditions")
    policies = tuple(docs[0]["policies"])
    if any(tuple(doc["policies"]) != policies for doc in docs):
        raise ValueError("policy sets differ between seed files")
    output = {}
    for policy in policies:
        rows = [doc["policies"][policy] for doc in docs]
        output[policy] = {
            "mean_oracle_queries_per_task": interval([r["mean_oracle_queries"] for r in rows]),
            "heldout_exact_task_rate": interval([
                r["heldout_exact_tasks"] / doc["tasks"] for r, doc in zip(rows, docs)
            ]),
            "mean_program_evaluations_per_task": interval([
                r["mean_program_evaluations_per_task"] for r in rows
            ]),
            "mean_synthesis_elapsed_ms_per_task": interval([
                r["mean_synthesis_elapsed_ms_per_task"] for r in rows
            ]),
            "mean_end_to_end_wall_ms_per_task": interval([
                r["mean_end_to_end_wall_ms_per_task"] for r in rows
            ]),
            "mean_end_to_end_cpu_ms_per_task": interval([
                r["mean_end_to_end_cpu_ms_per_task"] for r in rows
            ]),
            "total_heldout_evaluations": sum(r["total_heldout_evaluations"] for r in rows),
            "total_candidate_and_heldout_evaluations": sum(
                r["total_measured_candidate_and_heldout_evaluations"] for r in rows
            ),
            "resolved_tasks": sum(r["resolved_tasks_on_finite_query_pool"] for r in rows),
            "heldout_exact_tasks": sum(r["heldout_exact_tasks"] for r in rows),
            "tasks": sum(doc["tasks"] for doc in docs),
        }
    return {
        "seed_count": len(docs),
        "seeds": [doc["seed"] for doc in docs],
        "target_composition_depths": sorted({doc["target_composition_depth"] for doc in docs}),
        "redundant_alias_counts": sorted({doc.get("redundant_aliases", 0) for doc in docs}),
        "policies": output,
        "confidence_interval_method": "two-sided Student-t 95% CI across independent seed-level means; tasks are nested within seeds",
        "warning": "Synthetic bounded DSL benchmark only; intervals quantify seed variation, not external validity.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = aggregate(args.files)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
