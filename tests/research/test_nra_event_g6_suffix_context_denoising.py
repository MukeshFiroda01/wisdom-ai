import pytest

from research.nra_event.stateful_suffix_noise_tolerant import (
    suffix_majority_denoise,
    discover_suffix_denoised_edsm,
)


def test_suffix_context_zero_pools_by_current_event_and_uses_deterministic_tie_break():
    examples = [
        ((0, 1), (1, 0)),
        ((1, 1), (0, 1)),
    ]
    cleaned = suffix_majority_denoise(examples, context_length=0)
    assert cleaned[0][1][1] == 0
    assert cleaned[1][1][1] == 0


def test_suffix_context_preserves_inputs_and_rejects_invalid_traces():
    examples = [([0, 1], [0, 1]), ([1, 0], [1, 0])]
    before = [([*x], [*y]) for x, y in examples]
    first = suffix_majority_denoise(examples, context_length=1)
    second = suffix_majority_denoise(examples, context_length=1)
    assert first == second
    assert examples == before
    with pytest.raises(ValueError, match="non-negative"):
        suffix_majority_denoise(examples, context_length=-1)
    with pytest.raises(ValueError, match="one output"):
        suffix_majority_denoise([((0, 1), (0,))], context_length=1)


def test_suffix_denoised_edsm_handles_empty_and_valid_data():
    assert discover_suffix_denoised_edsm([], context_length=1) is None
    examples = [
        ((0, 1, 0), (0, 1, 0)),
        ((0, 1, 1), (0, 1, 1)),
        ((0, 1, 0), (1, 1, 0)),
        ((0, 1, 1), (0, 1, 1)),
    ]
    model = discover_suffix_denoised_edsm(examples, context_length=1)
    assert model is not None


@pytest.mark.parametrize(
    "examples",
    [
        [((0.9, 1), (0, 1))],
        [((0, True), (0, 1))],
        [((0, 1), ("1", 0))],
    ],
)
def test_suffix_denoiser_rejects_silent_symbol_coercion(examples):
    with pytest.raises(ValueError, match="symbols must be integers"):
        suffix_majority_denoise(examples, context_length=1)


def test_suffix_denoiser_accepts_integral_numpy_symbols():
    import numpy as np

    examples = [(np.asarray([0, 1], dtype=np.int64), np.asarray([1, 0], dtype=np.int64))]
    cleaned = suffix_majority_denoise(examples, context_length=1)
    assert cleaned == (((0, 1), (1, 0)),)


def test_hierarchical_suffix_backoff_shrinks_sparse_context_to_parent():
    from research.nra_event.stateful_suffix_noise_tolerant import hierarchical_suffix_denoise

    examples = [
        ((0, 1, 0), (0, 0, 0)),
        ((0, 1, 0), (0, 1, 1)),
        ((1, 1, 0), (1, 1, 1)),
        ((1, 1, 0), (1, 1, 1)),
        ((1, 1, 0), (1, 1, 1)),
        *[ ((2, 1, 0), (1, 1, 1)) for _ in range(20) ],
    ]
    cleaned = hierarchical_suffix_denoise(
        examples, context_length=2, prior_strength=20.0
    )
    # The rare (0, 1) context is pulled toward the better-supported (1) parent.
    assert cleaned[0][1][2] == 1


def test_hierarchical_suffix_backoff_validates_prior_and_symbols():
    from research.nra_event.stateful_suffix_noise_tolerant import hierarchical_suffix_denoise

    with pytest.raises(ValueError, match="finite positive"):
        hierarchical_suffix_denoise([((0,), (1,))], context_length=1, prior_strength=0)
    with pytest.raises(ValueError, match="finite positive"):
        hierarchical_suffix_denoise([((0,), (1,))], context_length=1, prior_strength=float("nan"))
    with pytest.raises(ValueError, match="symbols must be integers"):
        hierarchical_suffix_denoise([((0.5,), (1,))], context_length=1)


def test_hierarchical_backoff_leaves_unambiguous_clean_contexts_unchanged():
    from research.nra_event.stateful_suffix_noise_tolerant import hierarchical_suffix_denoise

    clean = [
        ((0, 1, 0), (0, 1, 0)),
        ((1, 1, 0), (1, 1, 1)),
    ]
    assert hierarchical_suffix_denoise(
        clean, context_length=2, prior_strength=16.0
    ) == tuple((tuple(x), tuple(y)) for x, y in clean)


def test_hierarchical_conflicting_context_excludes_target_label_from_its_own_vote():
    from research.nra_event.stateful_suffix_noise_tolerant import hierarchical_suffix_denoise

    examples = [
        ((0,), (0,)),
        ((0,), (1,)),
    ]
    cleaned = hierarchical_suffix_denoise(
        examples, context_length=0, prior_strength=1.0
    )
    # Each observation is judged using the other observation, not itself.
    assert cleaned == (
        ((0,), (1,)),
        ((0,), (0,)),
    )


def test_leave_one_out_backoff_can_correct_a_noisy_singleton_context():
    from research.nra_event.stateful_suffix_noise_tolerant import (
        hierarchical_suffix_denoise,
        hierarchical_suffix_denoise_leave_one_out,
    )

    examples = [((0, 0), (0, 0)) for _ in range(20)]
    examples.append(((1, 0), (0, 1)))
    conservative = hierarchical_suffix_denoise(
        examples, context_length=1, prior_strength=4.0
    )
    adaptive = hierarchical_suffix_denoise_leave_one_out(
        examples, context_length=1, prior_strength=4.0
    )
    # The conservative method treats the one-label suffix as certain. The
    # leave-one-out candidate excludes that label and backs off to its parent.
    assert conservative[-1][1][1] == 1
    assert adaptive[-1][1][1] == 0


def test_leave_one_out_backoff_exposes_rare_true_exception_tradeoff():
    from research.nra_event.stateful_suffix_noise_tolerant import (
        hierarchical_suffix_denoise_leave_one_out,
    )

    examples = [((0, 0), (0, 0)) for _ in range(20)]
    examples.append(((1, 0), (0, 1)))
    # In this construction the singleton label is a genuine exception, not
    # noise. Backoff still overwrites it; this is a known failure mode that
    # the clean-condition benchmark must measure rather than hide.
    adaptive = hierarchical_suffix_denoise_leave_one_out(
        examples, context_length=1, prior_strength=4.0
    )
    assert adaptive[-1][1][1] == 0


def test_g6_benchmark_routes_leave_one_out_denoiser_to_edsm():
    from research.nra_event.benchmark_g6_compositional_noise import _safe_discover

    examples = [((0, 0), (0, 0)) for _ in range(20)]
    examples.append(((1, 0), (0, 1)))
    model = _safe_discover(
        examples,
        suffix_context_length=1,
        denoiser="hierarchical_leave_one_out",
        prior_strength=4.0,
    )
    assert model is not None


def test_g6_tuning_selects_worst_case_lower_bound_not_best_single_noise_level():
    from research.nra_event.benchmark_g6_hierarchical_denoising_sweep import (
        _select_configuration,
    )

    rows = [
        {
            "denoiser": "hierarchical",
            "configuration": {"context_length": 2, "prior_strength": 4.0},
            "clean_advantage": {"seed_values": [0.10] * 10},
            "matched_budget": {
                "0.01": {"retention_95_ci": [0.70, 0.80]},
                "0.05": {"retention_95_ci": [0.10, 0.20]},
                "0.1": {"retention_95_ci": [0.60, 0.70]},
            },
        },
        {
            "denoiser": "hierarchical_leave_one_out",
            "configuration": {"context_length": 1, "prior_strength": 1.0},
            "clean_advantage": {"seed_values": [0.20] * 10},
            "matched_budget": {
                "0.01": {"retention_95_ci": [0.30, 0.50]},
                "0.05": {"retention_95_ci": [0.40, 0.60]},
                "0.1": {"retention_95_ci": [0.35, 0.55]},
            },
        },
    ]
    assert _select_configuration(rows) is rows[1]


def test_g6_tuning_rejects_rows_with_missing_retention_interval():
    from research.nra_event.benchmark_g6_hierarchical_denoising_sweep import (
        _select_configuration,
    )

    rows = [{
        "denoiser": "hierarchical",
        "configuration": {"context_length": 1, "prior_strength": 1.0},
        "matched_budget": {
            "0.01": {"retention_95_ci": None},
            "0.05": {"retention_95_ci": [0.2, 0.4]},
        },
    }]
    assert _select_configuration(rows) is None


def test_selective_denoiser_preserves_singleton_context_as_ambiguous():
    from research.nra_event.stateful_suffix_noise_tolerant import (
        hierarchical_suffix_denoise_selective,
    )

    examples = [((0, 0), (0, 0)) for _ in range(20)]
    examples.append(((1, 0), (0, 1)))
    cleaned = hierarchical_suffix_denoise_selective(
        examples, context_length=1, prior_strength=4.0,
        min_alternative_support=2, min_parent_confidence=0.90,
    )
    # A singleton suffix has no evidence to distinguish a rare true exception
    # from one corrupted label, so selective denoising must abstain.
    assert cleaned[-1][1][1] == 1


def test_selective_denoiser_corrects_only_repeated_context_conflict_with_parent_support():
    from research.nra_event.stateful_suffix_noise_tolerant import (
        hierarchical_suffix_denoise_selective,
    )

    examples = [((1, 0), (0, 0)) for _ in range(20)]
    examples.append(((1, 0), (0, 1)))
    cleaned = hierarchical_suffix_denoise_selective(
        examples, context_length=1, prior_strength=1.0,
        min_alternative_support=2, min_parent_confidence=0.90,
    )
    assert cleaned[-1][1][1] == 0



def test_selective_denoiser_does_not_count_repeated_positions_as_independent_traces():
    from research.nra_event.stateful_suffix_noise_tolerant import (
        hierarchical_suffix_denoise_selective,
    )

    # The same context appears three times inside one trace with mixed labels.
    # It must not manufacture three independent votes for a correction.
    examples = [((1, 0, 1, 0, 1, 0), (0, 0, 0, 0, 0, 1))]
    cleaned = hierarchical_suffix_denoise_selective(
        examples, context_length=1, prior_strength=1.0,
        min_alternative_support=2, min_parent_confidence=0.90,
    )
    assert cleaned == tuple((tuple(x), tuple(y)) for x, y in examples)


def test_selective_denoiser_rejects_invalid_confidence_and_support():
    from research.nra_event.stateful_suffix_noise_tolerant import (
        hierarchical_suffix_denoise_selective,
    )

    with pytest.raises(ValueError, match="min_alternative_support"):
        hierarchical_suffix_denoise_selective(
            [((0,), (0,))], context_length=0, min_alternative_support=0
        )
    with pytest.raises(ValueError, match="min_parent_confidence"):
        hierarchical_suffix_denoise_selective(
            [((0,), (0,))], context_length=0, min_parent_confidence=0.4
        )



def test_selective_denoiser_reports_correction_coverage_and_abstention_reasons():
    from research.nra_event.stateful_suffix_noise_tolerant import (
        hierarchical_suffix_denoise_selective_with_diagnostics,
    )

    examples = [((1, 0), (0, 0)) for _ in range(20)]
    examples.append(((1, 0), (0, 1)))
    cleaned, diagnostics = hierarchical_suffix_denoise_selective_with_diagnostics(
        examples, context_length=1, prior_strength=1.0,
        min_alternative_support=2, min_parent_confidence=0.90,
    )

    assert cleaned[-1][1][1] == 0
    assert diagnostics["total_positions"] == sum(len(outputs) for _, outputs in examples)
    assert diagnostics["corrected_positions"] >= 1
    assert diagnostics["singleton_or_unambiguous_context_abstentions"] >= 0
    assert diagnostics["corrected_positions"] <= diagnostics["total_positions"]
    assert sum(
        diagnostics[key] for key in (
            "corrected_positions",
            "singleton_or_unambiguous_context_abstentions",
            "insufficient_independent_support_abstentions",
            "parent_confidence_abstentions",
            "already_agreed_no_correction",
        )
    ) == diagnostics["total_positions"]
