from research.nra_event.bounded_loop_synthesis import synthesize_single_loop_integer


def test_discovers_euclidean_style_loop_from_examples_and_generalizes() -> None:
    training = [
        (48, 18, 6),
        (21, 14, 7),
        (17, 13, 1),
        (100, 25, 25),
        (9, 9, 9),
    ]
    result = synthesize_single_loop_integer(training)
    assert result.program is not None
    assert result.program_text is not None
    assert result.programs_examined > 0
    assert all(result.apply(a, b) == expected for a, b, expected in training)

    unseen = [
        (391, 299, 23),
        (123456, 7890, 6),
        (1, 999, 1),
        (999, 1, 1),
        (65536, 4096, 4096),
    ]
    assert all(result.apply(a, b) == expected for a, b, expected in unseen)


def test_reports_no_solution_for_contradictory_examples() -> None:
    result = synthesize_single_loop_integer(
        [(1, 2, 3), (1, 2, 4)],
        max_steps=100,
    )
    assert result.program is None
    assert result.program_text is None

def test_discovers_signed_gcd_with_task_neutral_absolute_value() -> None:
    training = [
        (-48, 18, 6),
        (48, -18, 6),
        (-48, -18, 6),
        (0, -17, 17),
        (-19, 0, 19),
        (0, 0, 0),
        (999983, 999979, 1),
    ]
    result = synthesize_single_loop_integer(training)
    assert result.program is not None
    assert "abs(" in (result.program_text or "")
    unseen = [
        (-391, 299, 23),
        (123456, -7890, 6),
        (-1, -999, 1),
        (999, -1, 1),
        (0, 1_000_000, 1_000_000),
        (-1_000_000, 0, 1_000_000),
    ]
    assert all(result.apply(a, b) == expected for a, b, expected in unseen)



def test_rejects_boolean_step_budget() -> None:
    import pytest

    with pytest.raises(TypeError, match="max_steps must be an integer"):
        synthesize_single_loop_integer([(1, 1, 1)], max_steps=True)
