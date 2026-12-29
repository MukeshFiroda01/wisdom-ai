import pytest

from research.nra_event.benchmark_g3_exhaustive_semantic_classes import (
    ALPHABET,
    audit,
    finite_input_domain,
)


def test_finite_input_domain_is_complete_for_declared_lengths():
    inputs = finite_input_domain(2)
    expected = sum(len(ALPHABET) ** length for length in range(3))
    assert len(inputs) == expected
    assert inputs[0] == ()
    assert all(len(values) <= 2 for values in inputs)


def test_audit_finds_known_semantic_aliases_on_the_declared_domain():
    result = audit(max_depth=2, max_input_length=2)
    inputs = finite_input_domain(2)
    assert result["known_identity_checks"]["reverse_twice_is_identity_on_domain"]
    assert result["known_identity_checks"]["add_one_twice_equals_add_two_on_domain"]
    assert result["known_identity_checks"]["even_then_even_equals_even_on_domain"]
    assert result["known_identity_checks"]["even_then_odd_is_empty_on_domain"]
    assert result["known_identity_checks"]["odd_then_even_is_empty_on_domain"]
    assert result["programs_examined"] == 1 + 9 + 81
    assert result["nontrivial_equivalence_class_count"] > 0
    assert result["alias_excess_program_count"] > 0
    assert result["constant_empty_output_program_count"] > 0


def test_audit_explicitly_limits_equivalence_claim_to_finite_domain():
    result = audit(max_depth=1, max_input_length=1)
    assert "finite-domain observational equivalence only" in result["protocol"]["scope"]
    assert "not a proof" in result["warning"]


@pytest.mark.parametrize("bad", [-1, 1.5, True])
def test_finite_domain_rejects_invalid_max_length(bad):
    with pytest.raises(ValueError, match="non-negative integer"):
        finite_input_domain(bad)


def test_audit_is_deterministic():
    assert audit(max_depth=2, max_input_length=2) == audit(
        max_depth=2, max_input_length=2
    )
