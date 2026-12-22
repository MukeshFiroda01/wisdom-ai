"""Safe, non-eval interpreter for the pinned ExeDec DeepCoder DSL.

Implements the official DeepCoder integer/list semantics used by the benchmark.
Programs are parsed as a restricted token grammar and interpreted directly;
dataset strings are never passed to exec(), eval(), or ast.literal_eval().
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

SOURCE_COMMIT = "ef046ce2cc3fcd024e32f5dfe00e69700dac82ed"
SPLITS = (
    "NONE", "LENGTH_GENERALIZATION", "COMPOSE_DIFFERENT_CONCEPTS",
    "SWITCH_CONCEPT_ORDER", "COMPOSE_NEW_OP", "ADD_OP_FUNCTIONALITY",
)
_INT = re.compile(r"-?\d+\Z")
_VAR = re.compile(r"x[0-9]\Z")
_LAMBDAS = {
    "(+1)": lambda x: x + 1, "(-1)": lambda x: x - 1,
    "(*2)": lambda x: x * 2, "(/2)": lambda x: x // 2,
    "(*(-1))": lambda x: -x, "(**2)": lambda x: x ** 2,
    "(*3)": lambda x: x * 3, "(/3)": lambda x: x // 3,
    "(*4)": lambda x: x * 4, "(/4)": lambda x: x // 4,
    "(>0)": lambda x: x > 0, "(<0)": lambda x: x < 0,
    "(%2==0)": lambda x: x % 2 == 0, "(%2==1)": lambda x: x % 2 == 1,
    "(+)": lambda x, y: x + y, "(-)": lambda x, y: x - y,
    "(*)": lambda x, y: x * y, "(min)": min, "(max)": max,
}
_UNARY = {"Head", "Last", "Minimum", "Maximum", "Reverse", "Sort", "Sum"}
_BINARY = {"Take", "Drop", "Access"}
_HIGHER_UNARY = {"Map", "Filter", "Count", "Scanl1"}
_ALLOWED = _UNARY | _BINARY | _HIGHER_UNARY | {"ZipWith"}


class DeepCoderProgramError(ValueError):
    pass


def parse_result(text: str) -> int | list[int]:
    value = text.strip()
    if value.startswith("[") and value.endswith("]"):
        body = value[1:-1].strip()
        if not body:
            return []
        tokens = body.split()
        if not all(_INT.fullmatch(token) for token in tokens):
            raise DeepCoderProgramError("invalid integer-list literal")
        result = [int(token) for token in tokens]
    else:
        if not _INT.fullmatch(value):
            raise DeepCoderProgramError("invalid integer literal")
        result = int(value)
    if not _valid_result(result):
        raise DeepCoderProgramError("result outside official DeepCoder integer range")
    return result


def _valid_result(value: Any) -> bool:
    if type(value) is int:
        return -50 <= value <= 50
    if type(value) is list:
        return all(type(item) is int and -50 <= item <= 50 for item in value)
    return False


def parse_input_spec(spec: str) -> dict[str, int | list[int]]:
    values: dict[str, int | list[int]] = {}
    for assignment in spec.split("|"):
        parts = assignment.strip().split("=", 1)
        if len(parts) != 2:
            raise DeepCoderProgramError("malformed input assignment")
        name, raw = (part.strip() for part in parts)
        if not _VAR.fullmatch(name) or name in values:
            raise DeepCoderProgramError("invalid or duplicate input variable")
        values[name] = parse_result(raw)
    if not values:
        raise DeepCoderProgramError("empty input specification")
    return values


def parse_program(program: str) -> tuple[list[str], list[tuple[str, str, tuple[str, ...]]]]:
    inputs: list[str] = []
    statements: list[tuple[str, str, tuple[str, ...]]] = []
    defined: set[str] = set()
    found_statement = False
    for raw_line in program.split("|"):
        tokens = raw_line.strip().split()
        if len(tokens) < 3 or tokens[1] != "=" or not _VAR.fullmatch(tokens[0]):
            raise DeepCoderProgramError("malformed statement")
        lhs = tokens[0]
        if lhs in defined:
            raise DeepCoderProgramError("duplicate variable assignment")
        if tokens[2] == "INPUT":
            if found_statement or len(tokens) != 3:
                raise DeepCoderProgramError("INPUT must precede statements")
            inputs.append(lhs)
            defined.add(lhs)
            continue
        found_statement = True
        operation = tokens[2]
        if operation not in _ALLOWED:
            raise DeepCoderProgramError(f"unsupported operation: {operation}")
        args = tuple(tokens[3:])
        if operation in _UNARY and len(args) != 1:
            raise DeepCoderProgramError("wrong unary operation arity")
        if operation in _BINARY and len(args) != 2:
            raise DeepCoderProgramError("wrong binary operation arity")
        if operation in _HIGHER_UNARY:
            if len(args) != 2 or args[0] not in _LAMBDAS:
                raise DeepCoderProgramError("invalid higher-order unary arguments")
            if operation in {"Filter", "Count"} and args[0] not in {"(>0)", "(<0)", "(%2==0)", "(%2==1)"}:
                raise DeepCoderProgramError("predicate lambda required")
            if operation == "Map" and args[0] in {"(>0)", "(<0)", "(%2==0)", "(%2==1)", "(+)", "(-)", "(*)", "(min)", "(max)"}:
                raise DeepCoderProgramError("unary integer lambda required")
            if operation == "Scanl1" and args[0] not in {"(+)", "(-)", "(*)", "(min)", "(max)"}:
                raise DeepCoderProgramError("binary integer lambda required")
            references = args[1:]
        elif operation == "ZipWith":
            if len(args) != 3 or args[0] not in {"(+)", "(-)", "(*)", "(min)", "(max)"}:
                raise DeepCoderProgramError("invalid ZipWith arguments")
            references = args[1:]
        else:
            references = args
        if any(not _VAR.fullmatch(ref) or ref not in defined for ref in references):
            raise DeepCoderProgramError("reference to undefined variable")
        statements.append((lhs, operation, args))
        defined.add(lhs)
    if not inputs or not statements:
        raise DeepCoderProgramError("program must have inputs and a result statement")
    return inputs, statements


def _apply_statement(operation: str, args: tuple[str, ...], env: dict[str, Any]) -> Any:
    if operation in _UNARY:
        xs = env[args[0]]
        if type(xs) is not list:
            raise DeepCoderProgramError("list argument required")
        if operation == "Head":
            return xs[0] if xs else None
        if operation == "Last":
            return xs[-1] if xs else None
        if operation == "Minimum":
            return min(xs) if xs else None
        if operation == "Maximum":
            return max(xs) if xs else None
        if operation == "Reverse":
            return list(reversed(xs))
        if operation == "Sort":
            return sorted(xs)
        return sum(xs)
    if operation in _BINARY:
        n, xs = env[args[0]], env[args[1]]
        if type(n) is not int or type(xs) is not list:
            raise DeepCoderProgramError("integer and list arguments required")
        if operation == "Take":
            return xs[:n]
        if operation == "Drop":
            return xs[n:]
        return xs[n] if 0 <= n < len(xs) else None
    if operation in _HIGHER_UNARY:
        fn, xs = _LAMBDAS[args[0]], env[args[1]]
        if type(xs) is not list:
            raise DeepCoderProgramError("list argument required")
        if operation == "Map":
            return [fn(x) for x in xs]
        if operation == "Filter":
            return [x for x in xs if fn(x)]
        if operation == "Count":
            return len([x for x in xs if fn(x)])
        result = []
        for item in xs:
            result.append(item if not result else fn(result[-1], item))
        return result
    if operation == "ZipWith":
        fn, left, right = _LAMBDAS[args[0]], env[args[1]], env[args[2]]
        if type(left) is not list or type(right) is not list:
            raise DeepCoderProgramError("ZipWith list arguments required")
        return [fn(x, y) for x, y in zip(left, right)]
    raise DeepCoderProgramError(f"unsupported operation: {operation}")


def run_program(program: str, input_values: dict[str, int | list[int]]) -> int | list[int] | None:
    inputs, statements = parse_program(program)
    if set(input_values) != set(inputs):
        raise DeepCoderProgramError("input variables do not match program")
    if any(not _valid_result(value) for value in input_values.values()):
        raise DeepCoderProgramError("invalid input value")
    env = dict(input_values)
    for lhs, operation, args in statements:
        try:
            result = _apply_statement(operation, args, env)
        except (ArithmeticError, IndexError, KeyError, TypeError):
            return None
        if not _valid_result(result):
            return None
        env[lhs] = result
    return env[statements[-1][0]]


def evaluate_problem(problem: dict) -> dict:
    inputs = problem.get("inputs")
    outputs = problem.get("outputs")
    program = problem.get("program")
    if not isinstance(inputs, list) or not isinstance(outputs, list) or len(inputs) != len(outputs):
        raise DeepCoderProgramError("invalid problem I/O shape")
    if not isinstance(program, str):
        raise DeepCoderProgramError("program must be text")
    exact = 0
    for input_spec, expected_text in zip(inputs, outputs):
        parsed_inputs = parse_input_spec(input_spec)
        expected = parse_result(expected_text)
        actual = run_program(program, parsed_inputs)
        exact += int(actual == expected)
    return {"examples": len(inputs), "exact_examples": exact, "problem_exact": exact == len(inputs)}


def audit_deepcoder_test_data(data_root: Path) -> dict:
    splits = []
    for split in SPLITS:
        path = data_root / "test_data" / "deepcoder" / f"{split}.jsonl"
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        exact = parse_errors = runtime_mismatches = examples = exact_examples = 0
        for row in records:
            try:
                result = evaluate_problem(row)
            except (DeepCoderProgramError, TypeError, ValueError, KeyError) as exc:
                parse_errors += 1
                continue
            examples += result["examples"]
            exact_examples += result["exact_examples"]
            exact += int(result["problem_exact"])
            runtime_mismatches += int(not result["problem_exact"])
        splits.append({
            "split": split, "problems": len(records), "exact_programs": exact,
            "problem_exact_rate": exact / len(records) if records else None,
            "parse_errors": parse_errors, "runtime_mismatch_problems": runtime_mismatches,
            "io_examples": examples, "exact_io_examples": exact_examples,
            "io_exact_rate": exact_examples / examples if examples else None,
        })
    return {
        "source": "google-deepmind/exedec", "source_commit": SOURCE_COMMIT,
        "domain": "deepcoder", "files": len(splits),
        "problems": sum(row["problems"] for row in splits),
        "exact_programs": sum(row["exact_programs"] for row in splits),
        "parse_errors": sum(row["parse_errors"] for row in splits),
        "runtime_mismatch_problems": sum(row["runtime_mismatch_problems"] for row in splits),
        "splits": splits,
        "safety": "Restricted parser/interpreter only; no exec/eval or upstream runtime imports.",
        "scope": "Reference-program compatibility audit; not an NRA synthesis accuracy result.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit_deepcoder_test_data(args.data_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("problems", "exact_programs", "parse_errors", "runtime_mismatch_problems")}, indent=2))
