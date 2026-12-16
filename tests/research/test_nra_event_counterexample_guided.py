from research.nra_event.counterexample_guided import synthesize_with_counterexamples


def test_counterexample_refines_spurious_candidate_to_general_rule():
    # With one example, keep_odd is the first matching candidate. It fails
    # on [2, 2], where the oracle reveals that the intended operation is unique.
    result = synthesize_with_counterexamples(
        examples=[([1, 1], [1])],
        verifier_inputs=[[2, 2], [3, 3], [2, 3, 2]],
        oracle=lambda x: tuple(dict.fromkeys(x)),
        max_depth=1,
    )
    assert result.verified
    assert result.synthesis.program == ("unique",)
    assert result.counterexamples == (((2, 2), (2,)),)


def test_cegis_reports_unresolved_when_grammar_cannot_express_oracle():
    result = synthesize_with_counterexamples(
        examples=[([1, 2, 3], [1, 4, 9])],
        verifier_inputs=[[2, 3, 4]],
        oracle=lambda x: tuple(v * v for v in x),
        max_depth=2,
    )
    assert result.synthesis.program is None
    assert not result.verified


def test_cegis_requires_examples_and_positive_round_limit():
    import pytest

    with pytest.raises(ValueError):
        synthesize_with_counterexamples([], [[1]], lambda x: x)
    with pytest.raises(ValueError):
        synthesize_with_counterexamples([([1], [1])], [], lambda x: x, max_rounds=0)
