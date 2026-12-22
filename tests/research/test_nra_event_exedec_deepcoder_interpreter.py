import pytest

from research.nra_event.exedec_deepcoder_interpreter import (
    DeepCoderProgramError, evaluate_problem, parse_input_spec, parse_result,
    run_program,
)


def test_official_deepcoder_sample_programs_execute_exactly():
    problem = {
        "inputs": [
            "x0 = [ ] | x1 = [ 0 ]",
            "x0 = [ 1 0 6 9 1 ] | x1 = [ 9 ]",
            "x0 = [ 3 7 1 4 ] | x1 = [ -3 -1 ]",
        ],
        "outputs": ["[ ]", "[ 5 14 15 ]", "[ 4 5 9 ]"],
        "program": "x0 = INPUT | x1 = INPUT | x2 = Scanl1 (-) x0 | x3 = Map (*(-1)) x2 | x4 = Filter (>0) x3",
    }
    result = evaluate_problem(problem)
    assert result == {"examples": 3, "exact_examples": 3, "problem_exact": True}


def test_deepcoder_interpreter_supports_scan_zip_and_floor_division():
    program = "x0 = INPUT | x1 = Map (/3) x0 | x2 = Scanl1 (+) x1 | x3 = ZipWith (*) x1 x2 | x4 = Sum x3"
    assert run_program(program, {"x0": [1, 4, -4]}) == 1


def test_parser_rejects_untrusted_python_and_unknown_operations():
    with pytest.raises(DeepCoderProgramError):
        run_program("__import__('os').system('id')", {})
    with pytest.raises(DeepCoderProgramError):
        run_program("x0 = INPUT | x1 = Exec x0", {"x0": [1]})


def test_input_and_output_parser_rejects_non_integer_literals():
    with pytest.raises(DeepCoderProgramError):
        parse_result("[1, __import__('os')]")
    with pytest.raises(DeepCoderProgramError):
        parse_input_spec("x0 = [ 1 2 ] | x0 = [ 3 ]")


def test_deepcoder_interpreter_enforces_official_value_range():
    with pytest.raises(DeepCoderProgramError):
        parse_result("[ 51 ]")
    assert run_program("x0 = INPUT | x1 = Map (*4) x0", {"x0": [20]}) is None
