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


def test_every_psb2_problem_has_a_declared_schema_and_valid_example():
    from research.nra_event.psb2_adapter import PSB2_PROBLEMS
    from research.nra_event.psb2_evaluator import PSB2_TASK_SCHEMAS, validate_psb2_example

    examples = {
        "basement": {"input1": [-1], "output1": 0},
        "bouncing-balls": {"input1": 10.0, "input2": 5.0, "input3": 2, "output1": 20.0},
        "bowling": {"input1": "X", "output1": 10},
        "camel-case": {"input1": "a-b", "output1": "aB"},
        "coin-sums": {"input1": 1, "output1": 1, "output2": 0, "output3": 0, "output4": 0},
        "cut-vector": {"input1": [1], "output1": [1], "output2": []},
        "dice-game": {"input1": 1, "input2": 1, "output1": 0.0},
        "find-pair": {"input1": [1, 2], "input2": 3, "output1": 1, "output2": 2},
        "fizz-buzz": {"input1": 3, "output1": "Fizz"},
        "fuel-cost": {"input1": [6], "output1": 0},
        "gcd": {"input1": 1, "input2": 1, "output1": 1},
        "indices-of-substring": {"input1": "a", "input2": "a", "output1": [0]},
        "leaders": {"input1": [], "output1": []},
        "luhn": {"input1": [1] * 16, "output1": 16},
        "mastermind": {"input1": "BRWY", "input2": "BRWY", "output1": 0, "output2": 4},
        "middle-character": {"input1": "a", "output1": "a"},
        "paired-digits": {"input1": "12", "output1": 12},
        "shopping-list": {"input1": [1.0], "input2": [1.0], "output1": 1.0},
        "snow-day": {"input1": 0, "input2": 0.0, "input3": 0.0, "input4": 0.0, "output1": 0.0},
        "solve-boolean": {"input1": "t", "output1": True},
        "spin-words": {"input1": "", "output1": ""},
        "square-digits": {"input1": 0, "output1": "0"},
        "substitution-cipher": {"input1": "", "input2": "", "input3": "", "output1": ""},
        "twitter": {"input1": "", "output1": ""},
        "vector-distance": {"input1": [0.0], "input2": [0.0], "output1": 0.0},
    }
    assert set(PSB2_TASK_SCHEMAS) == set(PSB2_PROBLEMS)
    assert set(examples) == set(PSB2_PROBLEMS)
    for problem, row in examples.items():
        validate_psb2_example(problem, row)


def test_psb2_schema_rejects_invalid_domain_boundaries_and_mismatched_vectors():
    from research.nra_event.psb2_evaluator import validate_psb2_example

    with pytest.raises(ValueError, match="basement_vector"):
        validate_psb2_example("basement", {"input1": [101], "output1": 0})
    for count in (0, 21):
        with pytest.raises(ValueError, match="int_1_20"):
            validate_psb2_example(
                "bouncing-balls",
                {"input1": 10.0, "input2": 5.0, "input3": count, "output1": 20.0},
            )
    with pytest.raises(ValueError, match="shopping-list"):
        validate_psb2_example(
            "shopping-list",
            {"input1": [1.0, 2.0], "input2": [1.0], "output1": 0.0},
        )
    with pytest.raises(ValueError, match="boolean_expr"):
        validate_psb2_example("solve-boolean", {"input1": "tx", "output1": True})
    with pytest.raises(ValueError, match="luhn_vector"):
        validate_psb2_example("luhn", {"input1": [1] * 15, "output1": 0})
