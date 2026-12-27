"""G6 suffix-context denoising sensitivity sweep.

Ten-seed diagnostic across fixed context lengths. The original exact-prefix
majority learner is retained as a separate comparator. This is not a frozen
Track 6 acceptance run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from research.nra_event.benchmark_g6_compositional_noise import run as run_g6

DEFAULT_SEEDS = tuple(range(20261201, 20261211))
CONTEXT_LENGTHS = (0, 1, 2, 4)


def run(
    seeds: Sequence[int] = DEFAULT_SEEDS,
    context_lengths: Sequence[int] = CONTEXT_LENGTHS,
) -> dict:
    if len(seeds) < 10 or len(set(seeds)) != len(seeds):
        raise ValueError("at least ten unique seeds required")
    if not context_lengths or len(set(context_lengths)) != len(context_lengths):
        raise ValueError("context lengths must be non-empty and unique")
    if any(type(value) is not int or value < 0 for value in context_lengths):
        raise ValueError("context lengths must be non-negative integers")

    results = []
    for context in context_lengths:
        result = run_g6(tuple(seeds), suffix_context_length=context)
        results.append({
            "suffix_context_length": context,
            "protocol": result["protocol"],
            "summaries": result["summaries"],
            "bit_budget_matched_final_only_summaries": result[
                "bit_budget_matched_direct_final_only_summaries"
            ],
            "per_seed": result["per_seed"],
        })
    return {
        "protocol": {
            "seeds": list(seeds),
            "seed_count": len(seeds),
            "context_lengths_predeclared": list(context_lengths),
            "noise_conditions": [0.0, 0.01, 0.05, 0.10],
            "heldout_sequences_per_composed_task": 100,
            "selection_uses_heldout_labels": False,
            "frozen_track6_threshold_changed": False,
            "baseline": "exact-prefix majority denoising + EDSM remains separately measured in prior G6 results",
            "hypothesis": "bounded suffix context may reduce sparse exact-prefix memorization by pooling repeated local contexts",
            "risk": "suffixes may not identify latent Mealy state; pooling can merge distinct hidden states and increase bias",
        },
        "results": results,
        "interpretation_limit": "Synthetic binary Mealy composition only; this parameter sweep is diagnostic and does not establish external robustness.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--contexts", nargs="+", type=int, default=list(CONTEXT_LENGTHS))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = run(args.seeds, args.contexts)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(payload["protocol"], indent=2))
