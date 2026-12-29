"""G6 sample-budget sensitivity: paired seed-cluster comparison across episode counts.

The component route and direct controls receive equal aggregate input-event
counts. The final-only direct control is also output-bit matched. This is a
sample-size diagnostic, not a change to the frozen robustness protocol.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from research.nra_event.benchmark_g6_compositional_noise import NOISE_RATES, run as run_g6

DEFAULT_SEEDS = tuple(range(20261201, 20261211))
DEFAULT_EPISODE_BUDGETS = (8, 16, 32)


def run(
    seeds: Sequence[int] = DEFAULT_SEEDS,
    episode_budgets: Sequence[int] = DEFAULT_EPISODE_BUDGETS,
) -> dict:
    if len(seeds) < 10 or len(set(seeds)) != len(seeds):
        raise ValueError("at least ten unique seeds are required")
    if not episode_budgets or len(set(episode_budgets)) != len(episode_budgets):
        raise ValueError("episode budgets must be non-empty and unique")
    if any(type(value) is not int or value < 2 or value % 2 for value in episode_budgets):
        raise ValueError("episode budgets must be even integers >= 2")

    rows = []
    for budget in episode_budgets:
        result = run_g6(tuple(seeds), component_episodes=budget)
        protocol = result["protocol"]
        if protocol["direct_final_only_to_component_supervised_output_bit_ratio"] != 1.0:
            raise AssertionError("final-only direct comparator lost output-bit matching")
        if protocol["direct_to_component_supervised_output_bit_ratio"] != 2.0:
            raise AssertionError("primary direct comparator budget accounting changed")
        rows.append({
            "component_episodes_per_machine": budget,
            "direct_episodes_per_composed_task": protocol["direct_episodes_per_composed_task"],
            "component_supervised_output_bits_total": protocol["component_supervised_output_bits_total"],
            "direct_final_only_supervised_output_bits_total": protocol["direct_final_only_supervised_output_bits_total"],
            "primary_direct_supervised_output_bits_total": protocol["direct_supervised_output_bits_total"],
            "clean_advantage_seed_summary": result["clean_advantage_seed_summary"],
            "primary_direct_comparator": result["summaries"],
            "bit_budget_matched_final_only_comparator": result["bit_budget_matched_direct_final_only_summaries"],
            "per_seed": result["per_seed"],
        })
    return {
        "protocol": {
            "purpose": "sample-size sensitivity of compositional reuse under noisy component demonstrations",
            "seeds": list(seeds),
            "seed_count": len(seeds),
            "episode_budgets_predeclared": list(episode_budgets),
            "noise_rates": list(NOISE_RATES),
            "training_episode_budget": "component_episodes_per_machine; direct episodes per pair = component episodes / 2",
            "input_event_budget": "matched between component route and direct route within each budget",
            "output_bit_budget": "primary direct comparator receives 2x component bits; final-only direct comparator is exactly bit matched",
            "bootstrap_unit": "seed cluster",
            "bootstrap_replicates": 20000,
            "cross_budget_pairing": "same seed list; generated training and held-out sequences are independently regenerated per budget, so this is seed-paired rather than example-identical",
            "frozen_acceptance_threshold_changed": False,
        },
        "results_by_episode_budget": rows,
        "interpretation_limit": "This is a synthetic binary Mealy-machine sample-size sensitivity analysis. It cannot by itself establish robustness or external generalisation.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--episode-budgets", nargs="+", type=int, default=list(DEFAULT_EPISODE_BUDGETS))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = run(args.seeds, args.episode_budgets)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "protocol": payload["protocol"],
        "budgets": [{
            "component_episodes_per_machine": row["component_episodes_per_machine"],
            "clean_advantage": row["clean_advantage_seed_summary"]["mean"],
            "primary_retention": row["primary_direct_comparator"],
            "bit_matched_retention": row["bit_budget_matched_final_only_comparator"],
        } for row in payload["results_by_episode_budget"]],
    }, indent=2))
