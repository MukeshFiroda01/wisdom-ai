"""Paired G6 noise audit for compositional FSM reuse under matched event counts."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import numpy as np

from research.nra_event.benchmark_g4_equal_supervision_control import _machine
from research.nra_event.stateful_composition import compose_stateful_primitives
from research.nra_event.stateful_noise_tolerant_edsm import discover_noise_tolerant_edsm
from research.nra_event.stateful_suffix_noise_tolerant import (
    discover_suffix_denoised_edsm,
    discover_hierarchical_suffix_denoised_edsm,
    discover_hierarchical_suffix_leave_one_out_edsm,
    discover_hierarchical_suffix_selective_edsm,
    hierarchical_suffix_denoise_selective_with_diagnostics,
)
from research.nra_event.stateful_edsm import discover_edsm_mealy

SEEDS = tuple(range(20261201, 20261231))
NOISE_RATES = (0.01, 0.05, 0.10)
COMPONENTS_PER_SIDE = 4
COMPONENT_EPISODES = 16
TRAIN_LENGTH = 12
HELDOUT_PER_PAIR = 100
HELDOUT_LENGTH = 12
DIRECT_EPISODES_PER_PAIR = (2 * COMPONENTS_PER_SIDE * COMPONENT_EPISODES) // (COMPONENTS_PER_SIDE ** 2)
BOOTSTRAP_REPLICATES = 20_000





def _unique_component_traces(machine, rng: random.Random, count: int, length: int):
    traces = []
    seen = set()
    attempts = 0
    while len(traces) < count and attempts < count * 100:
        attempts += 1
        events = tuple(rng.randrange(2) for _ in range(length))
        if events in seen:
            continue
        outputs = machine.apply(events)
        if outputs is None:
            raise AssertionError("generated component machine must be complete")
        seen.add(events)
        traces.append((events, outputs))
    if len(traces) != count:
        raise RuntimeError("could not sample enough unique component training sequences")
    return traces


def _unique_paired_traces(first, second, rng: random.Random, count: int, length: int, forbidden):
    traces = []
    seen = set(forbidden)
    attempts = 0
    while len(traces) < count and attempts < count * 100:
        attempts += 1
        events = tuple(rng.randrange(2) for _ in range(length))
        if events in seen:
            continue
        intermediate = first.apply(events)
        if intermediate is None:
            raise AssertionError("generated first component must be complete")
        final = second.apply(intermediate)
        if final is None:
            raise AssertionError("generated second component must be complete")
        encoded = tuple(2 * mid + out for mid, out in zip(intermediate, final))
        seen.add(events)
        traces.append((events, encoded))
    if len(traces) != count:
        raise RuntimeError("could not sample enough unique direct training sequences")
    return traces


def _flip_binary_trace(trace, rng: random.Random, rate: float):
    inputs, outputs = trace
    return inputs, tuple(int(value) ^ int(rng.random() < rate) for value in outputs)


def _flip_encoded_trace(trace, rng: random.Random, rate: float):
    inputs, outputs = trace
    encoded = []
    for value in outputs:
        intermediate, final = divmod(int(value), 2)
        intermediate ^= int(rng.random() < rate)
        final ^= int(rng.random() < rate)
        encoded.append(2 * intermediate + final)
    return inputs, tuple(encoded)


def _score_final(model, heldout):
    exact = 0
    for inputs, expected in heldout:
        encoded = model.apply(inputs)
        actual = None if encoded is None else tuple(int(v) % 2 for v in encoded)
        exact += int(actual == expected)
    return exact / len(heldout), int(exact == len(heldout))


def _score_composed(model, heldout):
    if model is None:
        return 0.0, 0
    exact = 0
    for inputs, expected in heldout:
        actual = model.apply(inputs)
        exact += int(actual == expected)
    return exact / len(heldout), int(exact == len(heldout))


def _safe_discover(
    traces,
    suffix_context_length: int | None = None,
    denoiser: str = "majority",
    prior_strength: float = 4.0,
    diagnostics_out: list[dict] | None = None,
):
    try:
        if denoiser == "majority":
            if suffix_context_length is None:
                return discover_noise_tolerant_edsm(traces)
            return discover_suffix_denoised_edsm(
                traces, context_length=suffix_context_length
            )
        if denoiser in {"hierarchical", "hierarchical_leave_one_out", "hierarchical_selective"}:
            if suffix_context_length is None:
                raise ValueError("hierarchical denoising requires a suffix context length")
            if denoiser == "hierarchical_leave_one_out":
                return discover_hierarchical_suffix_leave_one_out_edsm(
                    traces, context_length=suffix_context_length,
                    prior_strength=prior_strength,
                )
            if denoiser == "hierarchical_selective":
                cleaned, diagnostics = hierarchical_suffix_denoise_selective_with_diagnostics(
                    traces, context_length=suffix_context_length,
                    prior_strength=prior_strength,
                )
                if diagnostics_out is not None:
                    diagnostics_out.append(diagnostics)
                return discover_edsm_mealy(cleaned)
            return discover_hierarchical_suffix_denoised_edsm(
                traces, context_length=suffix_context_length,
                prior_strength=prior_strength,
            )
        raise ValueError("denoiser must be majority, hierarchical, hierarchical_leave_one_out, or hierarchical_selective")
    except (ValueError, ArithmeticError):
        return None


def _seed_run(
    seed: int,
    component_episodes: int = COMPONENT_EPISODES,
    suffix_context_length: int | None = None,
    denoiser: str = "majority",
    prior_strength: float = 4.0,
) -> dict:
    if type(component_episodes) is not int or component_episodes < 2 or component_episodes % 2:
        raise ValueError("component_episodes must be an even integer >= 2")
    root = random.Random(seed)
    machine_rng = random.Random(root.randrange(2**32))
    data_rng = random.Random(root.randrange(2**32))
    first_truth = [_machine(machine_rng) for _ in range(COMPONENTS_PER_SIDE)]
    second_truth = [_machine(machine_rng) for _ in range(COMPONENTS_PER_SIDE)]

    if TRAIN_LENGTH != HELDOUT_LENGTH:
        raise ValueError("strict-disjoint robustness requires equal train and held-out sequence lengths")
    component_clean = []
    for group in (first_truth, second_truth):
        for machine in group:
            component_clean.append(
                _unique_component_traces(machine, data_rng, component_episodes, TRAIN_LENGTH)
            )

    direct_total_episode_symbols = 2 * COMPONENTS_PER_SIDE * component_episodes
    direct_per_pair, remainder = divmod(direct_total_episode_symbols, COMPONENTS_PER_SIDE ** 2)
    if remainder:
        raise ValueError("component episode budget cannot be exactly matched by integer direct episodes")
    direct_clean = {}
    heldout = {}
    heldout_overlap = {}
    for i, first in enumerate(first_truth):
        for j, second in enumerate(second_truth):
            component_traces = component_clean[i] + component_clean[COMPONENTS_PER_SIDE + j]
            component_inputs = {tuple(events) for events, _ in component_traces}
            direct_clean[(i, j)] = _unique_paired_traces(
                first, second, data_rng, direct_per_pair, TRAIN_LENGTH, component_inputs
            )
            truth = compose_stateful_primitives(first, second)
            direct_inputs = {tuple(events) for events, _ in direct_clean[(i, j)]}
            forbidden = component_inputs | direct_inputs
            test_inputs = set()
            test_rows = []
            attempts = 0
            max_attempts = HELDOUT_PER_PAIR * 100
            while len(test_rows) < HELDOUT_PER_PAIR and attempts < max_attempts:
                attempts += 1
                events = tuple(data_rng.randrange(2) for _ in range(HELDOUT_LENGTH))
                if events in forbidden or events in test_inputs:
                    continue
                outputs = truth.apply(events)
                if outputs is None:
                    raise AssertionError("generated truth machine must be complete")
                test_inputs.add(events)
                test_rows.append((events, outputs))
            if len(test_rows) != HELDOUT_PER_PAIR:
                raise RuntimeError("could not generate enough unique disjoint held-out sequences")
            heldout[(i, j)] = test_rows
            heldout_overlap[(i, j)] = {
                "component_train_test_overlap": len(component_inputs & test_inputs),
                "direct_train_test_overlap": len(direct_inputs & test_inputs),
                "component_unique_train_sequences": len(component_inputs),
                "direct_unique_train_sequences": len(direct_inputs),
                "heldout_unique_sequences": len(test_inputs),
                "train_sequence_length": TRAIN_LENGTH,
                "heldout_length": HELDOUT_LENGTH,
            }

    rows = []
    for noise_index, rate in enumerate((0.0,) + NOISE_RATES):
        noise_rng = random.Random(seed ^ (noise_index * 0x9E3779B1) ^ 0x6A09E667)
        learned_first = []
        learned_second = []
        selective_diagnostics = []
        for component_index, clean_traces in enumerate(component_clean):
            noisy = [
                _flip_binary_trace(trace, noise_rng, rate)
                for trace in clean_traces
            ]
            learned = _safe_discover(
                noisy, suffix_context_length, denoiser, prior_strength,
                diagnostics_out=selective_diagnostics,
            )
            (learned_first if component_index < COMPONENTS_PER_SIDE else learned_second).append(learned)

        compositional_scores = []
        direct_scores = []
        direct_final_only_scores = []
        compositional_failures = 0
        direct_failures = 0
        direct_final_only_failures = 0
        for i, first in enumerate(first_truth):
            for j, second in enumerate(second_truth):
                truth_heldout = heldout[(i, j)]
                left = learned_first[i]
                right = learned_second[j]
                composed = None
                if left is not None and right is not None:
                    try:
                        composed = compose_stateful_primitives(left, right)
                    except ValueError:
                        composed = None
                comp_score = _score_composed(composed, truth_heldout)
                compositional_scores.append(comp_score)
                compositional_failures += int(composed is None)

                direct_traces = [
                    _flip_encoded_trace(trace, noise_rng, rate)
                    for trace in direct_clean[(i, j)]
                ]
                try:
                    direct = discover_edsm_mealy(direct_traces)
                except ValueError:
                    direct = None
                if direct is None:
                    direct_score = (0.0, 0)
                    direct_failures += 1
                else:
                    direct_score = _score_final(direct, truth_heldout)
                direct_scores.append(direct_score)

                # Same direct demonstrations and input-event budget, but retain
                # only the final output bit. This matches the aggregate
                # component learners' supervised output-bit budget.
                final_only_traces = [
                    (inputs, tuple(int(value) % 2 for value in outputs))
                    for inputs, outputs in direct_traces
                ]
                try:
                    direct_final_only = discover_edsm_mealy(final_only_traces)
                except ValueError:
                    direct_final_only = None
                if direct_final_only is None:
                    direct_final_only_score = (0.0, 0)
                    direct_final_only_failures += 1
                else:
                    direct_final_only_score = _score_composed(
                        direct_final_only, truth_heldout
                    )
                direct_final_only_scores.append(direct_final_only_score)

        rows.append({
            "seed": seed,
            "noise_rate_per_output_bit": rate,
            "compositional_reuse": {
                "mean_exact_sequence_rate": float(np.mean([x[0] for x in compositional_scores])),
                "exact_composed_task_rate": float(np.mean([x[1] for x in compositional_scores])),
                "failed_component_compositions": compositional_failures,
            },
            "direct_edsm": {
                "mean_exact_sequence_rate": float(np.mean([x[0] for x in direct_scores])),
                "exact_composed_task_rate": float(np.mean([x[1] for x in direct_scores])),
                "failed_direct_models": direct_failures,
            },
            "direct_edsm_final_only_bit_matched": {
                "mean_exact_sequence_rate": float(np.mean([x[0] for x in direct_final_only_scores])),
                "exact_composed_task_rate": float(np.mean([x[1] for x in direct_final_only_scores])),
                "failed_direct_models": direct_final_only_failures,
            },
            "selective_denoising_diagnostics": (
                None if denoiser != "hierarchical_selective" else {
                    "component_models_with_diagnostics": len(selective_diagnostics),
                    "total_positions": sum(row["total_positions"] for row in selective_diagnostics),
                    "corrected_positions": sum(row["corrected_positions"] for row in selective_diagnostics),
                    "singleton_or_unambiguous_context_abstentions": sum(row["singleton_or_unambiguous_context_abstentions"] for row in selective_diagnostics),
                    "insufficient_independent_support_abstentions": sum(row["insufficient_independent_support_abstentions"] for row in selective_diagnostics),
                    "parent_confidence_abstentions": sum(row["parent_confidence_abstentions"] for row in selective_diagnostics),
                    "already_agreed_no_correction": sum(row["already_agreed_no_correction"] for row in selective_diagnostics),
                    "correction_coverage": (
                        sum(row["corrected_positions"] for row in selective_diagnostics)
                        / max(1, sum(row["total_positions"] for row in selective_diagnostics))
                    ),
                    "no_correction_rate": (
                        1.0 - sum(row["corrected_positions"] for row in selective_diagnostics)
                        / max(1, sum(row["total_positions"] for row in selective_diagnostics))
                    ),
                    "interpretation": "Correction coverage is the fraction of output positions changed by denoising; no-correction includes both abstentions and already-agreed labels and is not predictive-model coverage.",
                }
            ),
        })
    return {"seed": seed, "conditions": rows, "split_audit": {f"{i}-{j}": heldout_overlap[(i, j)] for i in range(COMPONENTS_PER_SIDE) for j in range(COMPONENTS_PER_SIDE)}}


def _bootstrap_retention(clean_advantages, stress_advantages, seed):
    clean = np.asarray(clean_advantages, dtype=np.float64)
    stress = np.asarray(stress_advantages, dtype=np.float64)
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(clean), size=(BOOTSTRAP_REPLICATES, len(clean)))
    clean_draws = clean[indices].mean(axis=1)
    stress_draws = stress[indices].mean(axis=1)
    valid = clean_draws > 0
    if valid.mean() < 0.95:
        return {
            "valid_bootstrap_fraction": float(valid.mean()),
            "retention_95_ci": None,
            "retention_mean": None,
            "threshold_pass": False,
        }
    ratios = stress_draws[valid] / clean_draws[valid]
    ci = [float(x) for x in np.quantile(ratios, [0.025, 0.975])]
    mean_clean = float(clean.mean())
    mean_stress = float(stress.mean())
    retention = mean_stress / mean_clean if mean_clean > 0 else None
    return {
        "mean_clean_advantage": mean_clean,
        "mean_stress_advantage": mean_stress,
        "retention_mean": retention,
        "retention_95_ci": ci,
        "valid_bootstrap_fraction": float(valid.mean()),
        "threshold_pass": bool(mean_clean > 0 and ci[0] >= 0.80),
    }


def run(
    seeds=SEEDS,
    component_episodes: int = COMPONENT_EPISODES,
    suffix_context_length: int | None = None,
    denoiser: str = "majority",
    prior_strength: float = 4.0,
    tuning_artifact_sha256: str | None = None,
) -> dict:
    if tuning_artifact_sha256 is not None and (
        not isinstance(tuning_artifact_sha256, str)
        or len(tuning_artifact_sha256) != 64
        or any(character not in "0123456789abcdef" for character in tuning_artifact_sha256)
    ):
        raise ValueError("tuning_artifact_sha256 must be a lowercase 64-character SHA-256")
    if denoiser not in {"majority", "hierarchical", "hierarchical_leave_one_out", "hierarchical_selective"}:
        raise ValueError("denoiser must be majority, hierarchical, hierarchical_leave_one_out, or hierarchical_selective")
    if denoiser in {"hierarchical", "hierarchical_leave_one_out", "hierarchical_selective"} and suffix_context_length is None:
        raise ValueError("hierarchical denoising requires suffix_context_length")
    if len(seeds) < 10 or len(set(seeds)) != len(seeds):
        raise ValueError("at least ten unique seeds required")
    if type(component_episodes) is not int or component_episodes < 2 or component_episodes % 2:
        raise ValueError("component_episodes must be an even integer >= 2")
    if suffix_context_length is not None and (
        type(suffix_context_length) is not int or suffix_context_length < 0
    ):
        raise ValueError("suffix_context_length must be None or a non-negative integer")
    per_seed = [
        _seed_run(
            int(seed), component_episodes, suffix_context_length,
            denoiser, prior_strength,
        )
        for seed in seeds
    ]
    clean_by_seed = {}
    stress_by_seed = {rate: {} for rate in NOISE_RATES}
    for row in per_seed:
        seed = row["seed"]
        clean = row["conditions"][0]
        clean_by_seed[seed] = (
            clean["compositional_reuse"]["exact_composed_task_rate"]
            - clean["direct_edsm"]["exact_composed_task_rate"]
        )
        for condition in row["conditions"][1:]:
            rate = condition["noise_rate_per_output_bit"]
            stress_by_seed[rate][seed] = (
                condition["compositional_reuse"]["exact_composed_task_rate"]
                - condition["direct_edsm"]["exact_composed_task_rate"]
            )
    clean_advantages = [clean_by_seed[s] for s in seeds]
    clean_final_only_advantages = [
        row["conditions"][0]["compositional_reuse"]["exact_composed_task_rate"]
        - row["conditions"][0]["direct_edsm_final_only_bit_matched"]["exact_composed_task_rate"]
        for row in per_seed
    ]
    stress_final_only_by_seed = {rate: {} for rate in NOISE_RATES}
    for row in per_seed:
        seed = row["seed"]
        for condition in row["conditions"][1:]:
            rate = condition["noise_rate_per_output_bit"]
            stress_final_only_by_seed[rate][seed] = (
                condition["compositional_reuse"]["exact_composed_task_rate"]
                - condition["direct_edsm_final_only_bit_matched"]["exact_composed_task_rate"]
            )
    summaries = {}
    for index, rate in enumerate(NOISE_RATES):
        stress_advantages = [stress_by_seed[rate][s] for s in seeds]
        result = _bootstrap_retention(
            clean_advantages, stress_advantages, 20261231 + index
        )
        result.update({
            "noise_rate_per_output_bit": rate,
            "positive_clean_advantage_seeds": int(sum(x > 0 for x in clean_advantages)),
            "seed_count": len(seeds),
        })
        summaries[str(rate)] = result
    bit_matched_summaries = {}
    for index, rate in enumerate(NOISE_RATES):
        stress_advantages = [stress_final_only_by_seed[rate][s] for s in seeds]
        result = _bootstrap_retention(
            clean_final_only_advantages,
            stress_advantages,
            20261301 + index,
        )
        result.update({
            "noise_rate_per_output_bit": rate,
            "positive_clean_advantage_seeds": int(
                sum(x > 0 for x in clean_final_only_advantages)
            ),
            "seed_count": len(seeds),
            "comparator": "direct EDSM trained only on final output bits",
        })
        bit_matched_summaries[str(rate)] = result

    # A robustness claim must survive both the information-richer direct
    # comparator and the output-bit-budget-matched direct comparator.
    gate_acceptance = {
        "unmatched_direct_comparator_all_noise_levels": all(
            row["threshold_pass"] for row in summaries.values()
        ),
        "bit_budget_matched_direct_comparator_all_noise_levels": all(
            row["threshold_pass"] for row in bit_matched_summaries.values()
        ),
        "overall_threshold_pass": (
            all(row["threshold_pass"] for row in summaries.values())
            and all(row["threshold_pass"] for row in bit_matched_summaries.values())
        ),
        "required_noise_levels": [str(rate) for rate in NOISE_RATES],
        "required_lower_95_retention_bound": 0.80,
    }

    return {
        "protocol": {
            "seeds": list(seeds),
            "independent_seed_count": len(seeds),
            "composed_tasks_per_seed": COMPONENTS_PER_SIDE**2,
            "component_episodes_per_machine": component_episodes,
            "direct_episodes_per_composed_task": component_episodes // 2,
            "training_event_symbols_per_route": 2 * COMPONENTS_PER_SIDE * component_episodes * TRAIN_LENGTH,
            "component_training_episode_count_total": 2 * COMPONENTS_PER_SIDE * component_episodes,
            "direct_training_episode_count_total": (COMPONENTS_PER_SIDE ** 2) * (component_episodes // 2),
            "component_supervised_output_bits_total": 2 * COMPONENTS_PER_SIDE * component_episodes * TRAIN_LENGTH,
            "direct_supervised_output_bits_total": (COMPONENTS_PER_SIDE ** 2) * (component_episodes // 2) * TRAIN_LENGTH * 2,
            "direct_final_only_supervised_output_bits_total": (COMPONENTS_PER_SIDE ** 2) * (component_episodes // 2) * TRAIN_LENGTH,
            "direct_final_only_to_component_supervised_output_bit_ratio": 1.0,
            "direct_to_component_supervised_output_bit_ratio": (
                (COMPONENTS_PER_SIDE ** 2) * (component_episodes // 2) * TRAIN_LENGTH * 2
                / (2 * COMPONENTS_PER_SIDE * component_episodes * TRAIN_LENGTH)
            ),
            "budget_interpretation": "Matched episode and input-event-symbol counts. The direct learner receives a paired two-bit intermediate/final output symbol per event, so its raw supervised output-bit budget is twice the component learners' aggregate. This is reported explicitly; the comparison is not claimed to be bit-budget matched.",
            "heldout_sequences_per_composed_task": HELDOUT_PER_PAIR,
            "training_sequence_length": TRAIN_LENGTH,
            "heldout_sequence_length": HELDOUT_LENGTH,
            "strict_disjoint_sequence_split": "equal train/test horizons; unique held-out sequences explicitly rejected if present in either relevant component training inputs or direct learner training inputs",
            "heldout_split": "unique per pair and explicitly disjoint from both component learners and the direct equal-supervision learner training inputs",
            "component_learner": (
                "prefix-conditioned majority denoising followed by the independent EDSM-inspired Mealy state merger"
                if suffix_context_length is None
                else f"{denoiser} (context_length={suffix_context_length}, prior_strength={prior_strength}) followed by the independent EDSM-inspired Mealy state merger"
            ),
            "suffix_context_length": suffix_context_length,
            "denoiser": denoiser,
            "prior_strength": prior_strength if denoiser in {"hierarchical", "hierarchical_leave_one_out", "hierarchical_selective"} else None,
            "tuning_artifact_sha256": tuning_artifact_sha256,
            "noise": "independent bit flips applied to both intermediate and final training output labels; held-out labels remain clean",
            "comparison": "Primary direct EDSM receives two supervised output bits per event, so the raw output-bit budgets are not matched: it has twice the aggregate component output-bit budget. An additional direct-final-only EDSM control uses the same direct episodes and input events but only the final output bit, matching the component route's aggregate output-bit budget.",
            "primary_metric": "exact composed-task rate",
            "retention": "mean paired stress advantage / mean paired clean advantage; seed-cluster percentile bootstrap",
            "acceptance": "positive clean advantage and lower 95% retention bound >=0.80 at every declared stress level",
            "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        },
        "clean_advantage_seed_summary": {
            "mean": float(np.mean(clean_advantages)),
            "positive_seeds": int(sum(x > 0 for x in clean_advantages)),
            "seed_values": clean_advantages,
        },
        "summaries": summaries,
        "bit_budget_matched_direct_final_only_summaries": bit_matched_summaries,
        "gate_acceptance": gate_acceptance,
        "per_seed": per_seed,
        "scope_warning": "Synthetic binary Mealy-machine composition only; no real-world sequence domain or independent reproduction.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=list(SEEDS))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--denoiser", choices=("majority", "hierarchical", "hierarchical_leave_one_out", "hierarchical_selective"), default="majority")
    parser.add_argument("--suffix-context-length", type=int, default=None)
    parser.add_argument("--prior-strength", type=float, default=4.0)
    parser.add_argument("--tuning-artifact-sha256", default=None)
    args = parser.parse_args()
    payload = run(
        tuple(args.seeds),
        suffix_context_length=args.suffix_context_length,
        denoiser=args.denoiser,
        prior_strength=args.prior_strength,
        tuning_artifact_sha256=args.tuning_artifact_sha256,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "unmatched_direct_comparator": payload["summaries"],
        "bit_budget_matched_direct_comparator": payload["bit_budget_matched_direct_final_only_summaries"],
        "gate_acceptance": payload["gate_acceptance"],
    }, indent=2))
