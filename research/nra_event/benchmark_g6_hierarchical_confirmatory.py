"""Select a G6 hierarchical denoiser using tuning data, then confirm independently."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from research.nra_event.benchmark_g6_compositional_noise import run
from research.nra_event.benchmark_g6_hierarchical_denoising_sweep import CONFIGURATIONS

CONFIRMATORY_SEEDS = tuple(range(20261301, 20261331))


def select_configuration(tuning: dict) -> tuple[dict, float]:
    """Apply the predeclared maximin lower-CI rule across both comparators."""
    rows = tuning.get("results")
    if not isinstance(rows, list) or not rows:
        raise ValueError("tuning artifact has no result rows")
    scored = []
    for row in rows:
        config = row.get("configuration")
        if config not in CONFIGURATIONS:
            raise ValueError("tuning artifact contains an unregistered configuration")
        clean = row.get("clean_advantage")
        clean_mean = clean.get("mean") if isinstance(clean, dict) else None
        if (
            isinstance(clean_mean, bool)
            or not isinstance(clean_mean, (int, float))
            or not math.isfinite(clean_mean)
            or clean_mean <= 0
        ):
            continue
        summaries = (
            row.get("matched_budget"),
            row.get("unmatched_budget"),
        )
        lower_bounds = []
        for summary in summaries:
            if not isinstance(summary, dict):
                lower_bounds = []
                break
            for rate in ("0.01", "0.05", "0.1"):
                metric = summary.get(rate)
                ci = metric.get("retention_95_ci") if isinstance(metric, dict) else None
                if (
                    not isinstance(ci, list) or len(ci) != 2
                    or any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in ci)
                ):
                    lower_bounds = []
                    break
                lower_bounds.append(float(ci[0]))
            if not lower_bounds:
                break
        if len(lower_bounds) != 6:
            continue
        score = min(lower_bounds)
        scored.append((score, float(config["prior_strength"]), int(config["context_length"]), config))
    if not scored:
        raise ValueError("no configuration has complete retention confidence intervals; do not run confirmatory selection")
    # Highest worst-case lower bound; ties: lower prior, then shorter context.
    score, _, _, config = sorted(scored, key=lambda item: (-item[0], item[1], item[2]))[0]
    return dict(config), score


def run_confirmatory(tuning: dict, seeds=CONFIRMATORY_SEEDS) -> dict:
    if len(seeds) != 30 or len(set(seeds)) != 30:
        raise ValueError("confirmatory run requires exactly 30 unique predeclared seeds")
    tuning_seeds = set(tuning.get("protocol", {}).get("seeds", []))
    if tuning_seeds.intersection(seeds):
        raise ValueError("tuning and confirmatory seeds must be disjoint")
    config, selection_score = select_configuration(tuning)
    result = run(
        tuple(seeds),
        suffix_context_length=config["context_length"],
        denoiser="hierarchical",
        prior_strength=config["prior_strength"],
    )
    return {
        "selection": {
            "rule": "maximize the minimum 95% retention-CI lower bound across all three stress levels and both direct comparators; ties by lower prior strength then shorter context",
            "configuration": config,
            "minimum_tuning_lower_bound": selection_score,
            "tuning_seeds": sorted(tuning_seeds),
            "confirmatory_seeds": list(seeds),
        },
        "confirmatory": result,
        "interpretation": (
            "G6 pass only if the frozen benchmark reports positive clean advantage and "
            "the 95% retention lower bound is at least 0.80 at every stress level "
            "against both direct comparators."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tuning", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    tuning = json.loads(args.tuning.read_text(encoding="utf-8"))
    payload = run_confirmatory(tuning)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(payload["selection"], indent=2))
    print(json.dumps(payload["confirmatory"]["gate_acceptance"], indent=2))
