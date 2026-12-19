from __future__ import annotations

import math

import pytest

from research.nra_event.psb2_evaluator import evaluate_psb2_candidate


def test_evaluator_handles_ordered_inputs_and_exact_scalar_outputs() -> None:
    rows = [
        {"input2": 3, "input1": 2, "output1": 1},
        {"input1": 10, "input2": 4, "output1": 2},
    ]
    result = evaluate_psb2_candidate("gcd", math.gcd, rows)
    assert result.total == 2
    assert result.correct == 2
    assert result.incorrect == 0
    assert result.exceptions == 0
    assert result.accuracy == 1.0
    assert result.coverage == 1.0
    assert result.p95_case_ms >= 0


def test_evaluator_handles_multiple_outputs_and_exact_float_outputs() -> None:
    mastermind_rows = [
        {"input1": "BRWY", "input2": "BWRY", "output1": 2, "output2": 2}
    ]
    result = evaluate_psb2_candidate(
        "mastermind", lambda code, guess: (2, 2), mastermind_rows
    )
    assert result.correct == 1

    float_rows = [{"input1": 6, "input2": 3, "output1": 2 / 3}]
    float_result = evaluate_psb2_candidate(
        "dice-game", lambda _a, _b: 2 / 3, float_rows
    )
    assert float_result.correct == 1


def test_evaluator_counts_exceptions_as_failures_and_lost_coverage() -> None:
    rows = [
        {"input1": 1, "input2": 1, "output1": 1},
        {"input1": 2, "input2": 2, "output1": 2},
    ]

    def partial(value: int, other: int) -> int:
        if value == 2:
            raise RuntimeError("candidate failed")
        return value

    result = evaluate_psb2_candidate("gcd", partial, rows)
    assert result.correct == 1
    assert result.incorrect == 1
    assert result.exceptions == 1
    assert result.accuracy == 0.5
    assert result.coverage == 0.5


def test_evaluator_rejects_non_contiguous_fields() -> None:
    rows = [{"input1": 1, "input3": 3, "output1": 4}]
    with pytest.raises(ValueError, match="contiguous"):
        evaluate_psb2_candidate("gcd", lambda *_: 4, rows)


def test_evaluator_rejects_rows_outside_declared_task_types() -> None:
    rows = [{"input1": 0, "input2": 3, "output1": 3}]
    with pytest.raises(ValueError, match="input type"):
        evaluate_psb2_candidate("gcd", lambda a, b: a + b, rows)


def test_wrong_answer_is_failure_but_not_missing_coverage() -> None:
    rows = [{"input1": 8, "input2": 4, "output1": 4}]
    result = evaluate_psb2_candidate("gcd", lambda _a, _b: 999, rows)
    assert result.correct == 0
    assert result.incorrect == 1
    assert result.exceptions == 0
    assert result.accuracy == 0.0
    assert result.coverage == 1.0
