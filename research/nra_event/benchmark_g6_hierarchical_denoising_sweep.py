"""Exploratory G6 grid for hierarchical suffix-denoising hyperparameters.

The fixed tuning seeds are disjoint from the later confirmatory seed set.
This sweep selects no gate pass; its output only nominates a configuration
for a separate, predeclared confirmatory run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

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
        clean = np.asarray(row["clean_advantage"]["seed_values"], dtype=np.float64)
        if clean.size < 10 or not np.isfinite(clean).all():
            continue
        rng = np.random.default_rng(20261231)
        indices = rng.integers(0, clean.size, size=(10000, clean.size))
        clean_lower = float(np.quantile(clean[indices].mean(axis=1), 0.025))
        # No positive clean-condition advantage means no confirmatory candidate.
        if float(clean.mean()) <= 0.0 or clean_lower <= 0.0:
            continue
        score = min(lower)
        config = row["configuration"]
        denoiser_order = 0 if row["denoiser"] == "hierarchical" else (1 if row["denoiser"] == "hierarchical_leave_one_out" else 2)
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
    for denoiser in ("hierarchical", "hierarchical_leave_one_out", "hierarchical_selective"):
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
    selected = _select_configuration(rows)
    selected_summary = None
    if selected is not None:
        selected_summary = {
            "denoiser": selected["denoiser"],
            "configuration": selected["configuration"],
            "minimum_bit_matched_retention_lower_95_bound": min(
                summary["retention_95_ci"][0]
                for summary in selected["matched_budget"].values()
            ),
        }
    return {
        "protocol": {
            "purpose": "hyperparameter tuning only; no G6 acceptance claim",
            "seeds": list(seeds),
            "denoisers": ["hierarchical", "hierarchical_leave_one_out", "hierarchical_selective"],
            "configurations": list(CONFIGURATIONS),
            "confirmatory_seeds_must_be_disjoint": True,
            "selection_rule": "require positive mean clean advantage and positive seed-cluster bootstrap 95% lower bound; require complete bit-budget-matched retention intervals at every stress level; then maximize the minimum retention lower bound. Ineligible rows are never sent to confirmation.",
            "gate_threshold_unchanged": 0.80,
        },
        "selected_configuration_for_disjoint_confirmation": selected_summary,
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
