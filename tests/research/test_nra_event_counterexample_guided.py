from research.nra_event.counterexample_guided import synthesize_with_counterexamples


def test_counterexample_refines_spurious_candidate_to_correct_rule():
    # The identity program fits [2, 2]. A mixed-parity verifier input
    # exposes that it is only an accidental fit, not the target rule.
    result = synthesize_with_counterexamples(
        examples=[([2, 2], [2, 2])],
        verifier_inputs=[[4, 5], [6, 7, 8]],
        oracle=lambda x: tuple(v for v in x if v % 2 == 0),
        max_depth=1,
    )
    assert result.verified
    assert result.synthesis.program == ("keep_even",)
    assert result.counterexamples == (((4, 5), (4,)),)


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
