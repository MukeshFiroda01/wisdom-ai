"""Exploratory G6 grid for hierarchical suffix-denoising hyperparameters.

The fixed tuning seeds are disjoint from the later confirmatory seed set.
This sweep selects no gate pass; its output only nominates a configuration
for a separate, predeclared confirmatory run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from research.nra_event.benchmark_g6_compositional_noise import run

TUNING_SEEDS = tuple(range(20261231, 20261241))
CONFIGURATIONS = (
    {"context_length": 1, "prior_strength": 1.0},
    {"context_length": 1, "prior_strength": 4.0},
    {"context_length": 2, "prior_strength": 1.0},
    {"context_length": 2, "prior_strength": 4.0},
    {"context_length": 2, "prior_strength": 16.0},
    {"context_length": 4, "prior_strength": 4.0},
)



def _select_configuration(rows):
    """Choose the best tuning row without treating missing CIs as zero."""
    ranked = []
    for row in rows:
        lower = [
            summary["retention_95_ci"][0]
            for summary in row["matched_budget"].values()
            if summary.get("retention_95_ci") is not None
        ]
        if len(lower) != len(row["matched_budget"]):
            continue
        score = min(lower)
        config = row["configuration"]
        denoiser_order = 0 if row["denoiser"] == "hierarchical" else 1
        ranked.append((
            -score,
            config["prior_strength"],
            config["context_length"],
            denoiser_order,
            row,
        ))
    if not ranked:
        return None
    return min(ranked, key=lambda item: item[:4])[4]



def run_sweep(seeds=TUNING_SEEDS):
    if len(seeds) < 10 or len(set(seeds)) != len(seeds):
        raise ValueError("at least ten unique tuning seeds required")
    rows = []
    for denoiser in ("hierarchical", "hierarchical_leave_one_out"):
        for config in CONFIGURATIONS:
            result = run(
                    tuple(seeds),
                    suffix_context_length=config["context_length"],
                    denoiser=denoiser,
                    prior_strength=config["prior_strength"],
                )
                rows.append({
                    "denoiser": denoiser,
                    "configuration": config,
                    "gate_acceptance": result["gate_acceptance"],
                    "clean_advantage": result["clean_advantage_seed_summary"],
                    "matched_budget": result["bit_budget_matched_direct_final_only_summaries"],
                    "unmatched_budget": result["summaries"],
                })
    return {
        "protocol": {
            "purpose": "hyperparameter tuning only; no G6 acceptance claim",
            "seeds": list(seeds),
            "denoisers": ["hierarchical", "hierarchical_leave_one_out"],
            "configurations": list(CONFIGURATIONS),
            "confirmatory_seeds_must_be_disjoint": True,
            "selection_rule": "nominate the configuration with the highest minimum bit-budget-matched retention lower confidence bound across all stress levels; ties resolved by lower prior strength then shorter context",
            "gate_threshold_unchanged": 0.80,
        },
        "selected_configuration_for_disjoint_confirmation": (
            None if _select_configuration(rows) is None else {
                "denoiser": _select_configuration(rows)["denoiser"],
                "configuration": _select_configuration(rows)["configuration"],
                "minimum_bit_matched_retention_lower_95_bound": min(
                    summary["retention_95_ci"][0]
                    for summary in _select_configuration(rows)["matched_budget"].values()
                ),
            }
        ),
        "results": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = run_sweep()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps([
        {
            "denoiser": row["denoiser"],
            "configuration": row["configuration"],
            "gate_acceptance": row["gate_acceptance"],
            "matched_retention_lower_bounds": {
                rate: summary["retention_95_ci"][0] if summary["retention_95_ci"] else None
                for rate, summary in row["matched_budget"].items()
            },
        }
        for row in payload["results"]
    ], indent=2))
