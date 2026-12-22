import pytest

from research.nra_event.exedec_robustfill_interpreter import (
    RobustFillProgramError, decode_program, evaluate_problem,
)


def test_robustfill_official_case_conversion_sample():
    problem = {
        "inputs": ["hELLO WORLD", "mUKESH", "tEST"],
        "outputs": ["Hello world", "Mukesh", "Test"],
        "program": "8 110",
    }
    assert evaluate_problem(problem) == {
        "examples": 3, "exact_examples": 3, "problem_exact": True
    }


def test_robustfill_decoder_rejects_python_and_invalid_token_ids():
    with pytest.raises(RobustFillProgramError):
        decode_program("__import__('os').system('id')")
    with pytest.raises(RobustFillProgramError):
        decode_program("99999")


def test_robustfill_decoder_rejects_empty_and_overlong_programs():
    with pytest.raises(RobustFillProgramError):
        decode_program("")
    with pytest.raises(RobustFillProgramError):
        decode_program(" ".join(["8"] * 257))
