from research.nra_event.benchmark_affine_transform_discovery import _wilson_upper_bound
from research.nra_event.affine_transform_discovery import (
    ModularAffine,
    apply_word,
    compose_modular_affine,
    discover_generators,
    discover_modular_affine,
    discover_validated_modular_affine,
)


def test_recovers_affine_map_from_demonstrations():
    n = 17
    expected = ModularAffine(5, 9, n)
    samples = [(x, expected.apply(x)) for x in (0, 1, 2, 4, 7, 11, 16)]
    assert discover_modular_affine(samples, n) == expected


def test_abstains_when_observations_are_ambiguous():
    assert discover_modular_affine([(0, 1)], 11) is None
    assert discover_modular_affine([], 11) is None


def test_rejects_inconsistent_or_invalid_observations():
    assert discover_modular_affine([(1, 2), (1, 3)], 7) is None
    assert discover_modular_affine([(7, 1)], 7) is None


def test_composition_preserves_noncommutative_order():
    n = 13
    rotation = ModularAffine(1, 1, n)
    reflection = ModularAffine(-1 % n, 0, n)
    sr = compose_modular_affine(reflection, rotation)
    rs = compose_modular_affine(rotation, reflection)
    assert sr != rs
    for x in range(n):
        assert sr.apply(x) == reflection.apply(rotation.apply(x))
        assert rs.apply(x) == rotation.apply(reflection.apply(x))


def test_apply_word_rejects_non_integer_and_boolean_symbols():
    import pytest

    generators = (ModularAffine(1, 1, 7),)
    for word in ((True,), (1.0,), ("0",), (-1,), (1,)):
        with pytest.raises(ValueError):
            apply_word(generators, word, 0)


def test_generator_discovery_and_unseen_word_generalization():
    n = 19
    generators = (ModularAffine(3, 2, n), ModularAffine(18, 4, n))
    demos = [
        [(x, g.apply(x)) for x in (0, 1, 2, 4, 8, 12, 18)]
        for g in generators
    ]
    learned = discover_generators(demos, n)
    assert learned == generators
    word = (0, 1, 0, 0, 1, 0, 1, 1, 0)
    for state in range(n):
        assert apply_word(learned, word, state) == apply_word(generators, word, state)


def test_negative_control_fdr_confidence_bound_exposes_underpowered_sample():
    assert _wilson_upper_bound(0, 100) > 0.01
    assert _wilson_upper_bound(0, 400) < 0.01
    assert _wilson_upper_bound(0, 0) is None


def test_duplicate_source_state_is_rejected_even_when_target_matches():
    assert discover_modular_affine([(1, 3), (1, 3), (2, 5)], 7) is None


def test_malformed_and_non_integer_demonstrations_are_rejected():
    assert discover_modular_affine([(0.0, 1), (1, 2)], 7) is None
    assert discover_modular_affine([(False, 1), (1, 2)], 7) is None
    assert discover_modular_affine([(0, 1, 2)], 7) is None
    assert discover_modular_affine([None], 7) is None


def test_non_sequence_demonstrations_are_rejected_without_raising():
    for demonstrations in (None, 7, 3.14, "not demonstrations", b"\x00"):
        assert discover_modular_affine(demonstrations, 7) is None
        assert discover_generators(demonstrations, 7) is None


def test_invalid_modulus_is_rejected_without_raising():
    for modulus in (True, 1, 0, -7, 7.0, "7"):
        assert discover_modular_affine([(0, 1), (1, 2)], modulus) is None

def test_wilson_upper_bound_rejects_invalid_binomial_inputs():
    import pytest

    for successes, trials in ((-1, 10), (11, 10), (1, -1), (True, 10), (0, True), (0.5, 10)):
        with pytest.raises(ValueError):
            _wilson_upper_bound(successes, trials)
    for z in (0, -1, True, float("inf"), float("nan")):
        with pytest.raises(ValueError):
            _wilson_upper_bound(0, 10, z)


def test_affine_benchmark_rejects_invalid_configuration():
    import pytest

    from research.nra_event.benchmark_affine_transform_discovery import run

    for kwargs in (
        {"tasks": 0},
        {"tasks": True},
        {"tasks": 1.5},
        {"modulus": 1},
        {"modulus": 2},
        {"modulus": 3},
        {"modulus": 4},
        {"modulus": 5},
        {"modulus": 7.0},
        {"modulus": True},
        {"seed": True},
    ):
        with pytest.raises(ValueError):
            run(**kwargs)



def test_heldout_metric_includes_nonabstaining_incorrect_discoveries(monkeypatch):
    import research.nra_event.benchmark_affine_transform_discovery as benchmark

    monkeypatch.setattr(
        benchmark,
        "discover_generators",
        lambda demonstrations, modulus: (
            ModularAffine(0, 0, modulus),
        ) if len(demonstrations) == 1 else (
            ModularAffine(0, 0, modulus),
            ModularAffine(0, 0, modulus),
        ),
    )
    result = benchmark.run(tasks=3, modulus=7, seed=17)

    assert result["recovered_generator_pairs"] == 0
    assert result["heldout_state_and_word_tests"] > 0
    assert result["heldout_exact_rate"] < 1.0

def test_structured_negative_controls_expose_heldout_false_acceptance():
    from research.nra_event.benchmark_affine_transform_discovery import run

    result = run(tasks=5, modulus=11, seed=20261220)

    assert result["structured_control_accepted_at_fit"] == 20
    assert result["structured_control_false_accepts_on_heldout"] == 20
    assert result["structured_control_conditional_false_discovery_rate"] == 1.0

def test_generator_discovery_abstains_on_empty_generator_list():
    assert discover_generators([], 11) is None


def test_validated_discovery_requires_disjoint_independent_holdout():
    n = 11
    expected = ModularAffine(3, 4, n)
    training = [(x, expected.apply(x)) for x in (0, 1, 2, 3, 4, 5, 6, 7)]
    validation = [(x, expected.apply(x)) for x in (8, 9, 10)]
    assert discover_validated_modular_affine(training, validation, n) == expected
    corrupted = [(8, (expected.apply(8) + 1) % n), *validation[1:]]
    assert discover_validated_modular_affine(training, corrupted, n) is None
    assert discover_validated_modular_affine(training, [(7, expected.apply(7))], n) is None
    assert discover_validated_modular_affine(training, [], n) is None


def test_three_way_structured_controls_measure_post_validation_audit_failures():
    from research.nra_event.benchmark_affine_transform_discovery import run

    result = run(tasks=100, modulus=31, seed=20261221)
    assert result["structured_control_accepted_at_fit"] == 400
    assert result["structured_control_false_accepts_on_heldout"] == 400
    assert result["validated_structured_control_attempts"] == 400
    # The candidate passes a disjoint validation set, then fails the untouched
    # audit set. Conditional FDR is therefore measurable rather than undefined.
    assert result["validated_structured_control_accepted"] == 400
    assert result["validated_structured_control_audit_trials"] == 400
    assert result["validated_structured_control_audit_failures"] == 400
    assert result["validated_structured_control_false_accepts"] == 400
    assert result["validated_structured_control_false_acceptance_rate"] == 1.0
    assert result["validated_structured_control_conditional_fdr_wilson_95_upper"] == 1.0
    assert result["validated_structured_control_false_acceptance_wilson_95_upper"] == 1.0


def test_modular_affine_rejects_invalid_construction_and_state():
    import pytest

    for args in ((1, 0, 0), (1, 0, True), (1.0, 0, 7), (1, False, 7)):
        with pytest.raises(ValueError):
            ModularAffine(*args)
    model = ModularAffine(-2, 15, 7)
    assert model == ModularAffine(5, 1, 7)
    for state in (-1, 7, True, 1.0):
        with pytest.raises(ValueError):
            model.apply(state)


def test_composition_and_word_application_reject_invalid_inputs():
    import pytest

    valid = ModularAffine(2, 1, 7)
    with pytest.raises(ValueError):
        compose_modular_affine(valid, "not a transform")
    with pytest.raises(ValueError):
        apply_word([], (), 0)
    with pytest.raises(ValueError):
        apply_word((valid, ModularAffine(1, 0, 11)), (), 0)
    with pytest.raises(ValueError):
        apply_word((valid,), None, 0)
    with pytest.raises(ValueError):
        apply_word((valid,), (), True)
