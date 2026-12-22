"""Safe direct interpreter for the pinned ExeDec RobustFill token DSL.

Uses the pinned Apache-2.0 RobustFill AST decoder and expression classes.
It never generates Python source and never calls exec/eval. Program token IDs
are decoded only through a fixed, locally vendored token table.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from research.nra_event.vendor.exedec_robustfill import dsl, tokens

SOURCE_COMMIT = "ef046ce2cc3fcd024e32f5dfe00e69700dac82ed"
SPLITS = (
    "NONE", "LENGTH_GENERALIZATION", "COMPOSE_DIFFERENT_CONCEPTS",
    "SWITCH_CONCEPT_ORDER", "COMPOSE_NEW_OP", "ADD_OP_FUNCTIONALITY",
)
ID_TO_TOKEN, _TOKEN_TO_ID = tokens.build_token_tables()


class RobustFillProgramError(ValueError):
    pass


def decode_program(program: str):
    if not isinstance(program, str) or not program.strip():
        raise RobustFillProgramError("program must be non-empty token text")
    raw = program.replace("|", " ").split()
    if not raw or len(raw) > 256:
        raise RobustFillProgramError("empty or overlong token sequence")
    try:
        encoding = [int(token) for token in raw]
    except ValueError as exc:
        raise RobustFillProgramError("program contains a non-integer token") from exc
    if any(token not in ID_TO_TOKEN or token in (0, 1, 2) for token in encoding):
        raise RobustFillProgramError("program contains an invalid or reserved token")
    try:
        return dsl.decode_program(encoding + [2], ID_TO_TOKEN)
    except (KeyError, IndexError, TypeError, ValueError, AssertionError) as exc:
        raise RobustFillProgramError("invalid RobustFill expression encoding") from exc


def evaluate_problem(problem: dict) -> dict:
    inputs = problem.get("inputs")
    outputs = problem.get("outputs")
    if not isinstance(inputs, list) or not isinstance(outputs, list) or len(inputs) != len(outputs):
        raise RobustFillProgramError("invalid problem I/O shape")
    if not all(isinstance(value, str) for value in inputs + outputs):
        raise RobustFillProgramError("RobustFill I/O examples must be strings")
    program = decode_program(problem.get("program"))
    exact = 0
    for value, expected in zip(inputs, outputs):
        try:
            actual = program(value)
        except (ArithmeticError, IndexError, KeyError, TypeError, ValueError, re.error) as exc:
            raise RobustFillProgramError("RobustFill expression failed") from exc
        exact += int(actual == expected)
    return {"examples": len(inputs), "exact_examples": exact, "problem_exact": exact == len(inputs)}


def audit_robustfill_test_data(data_root: Path) -> dict:
    splits = []
    for split in SPLITS:
        path = data_root / "test_data" / "robustfill" / f"{split}.jsonl"
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        exact = parse_errors = mismatches = examples = exact_examples = 0
        for row in records:
            try:
                result = evaluate_problem(row)
            except (RobustFillProgramError, TypeError, ValueError, KeyError) as exc:
                parse_errors += 1
                continue
            examples += result["examples"]
            exact_examples += result["exact_examples"]
            exact += int(result["problem_exact"])
            mismatches += int(not result["problem_exact"])
        splits.append({
            "split": split, "problems": len(records), "exact_programs": exact,
            "problem_exact_rate": exact / len(records) if records else None,
            "parse_errors": parse_errors, "runtime_mismatch_problems": mismatches,
            "io_examples": examples, "exact_io_examples": exact_examples,
            "io_exact_rate": exact_examples / examples if examples else None,
        })
    return {
        "source": "google-deepmind/exedec", "source_commit": SOURCE_COMMIT,
        "domain": "robustfill", "files": len(splits),
        "problems": sum(row["problems"] for row in splits),
        "exact_programs": sum(row["exact_programs"] for row in splits),
        "parse_errors": sum(row["parse_errors"] for row in splits),
        "runtime_mismatch_problems": sum(row["runtime_mismatch_problems"] for row in splits),
        "splits": splits,
        "safety": "Fixed token decoder and DSL AST interpreter only; no exec/eval or generated Python.",
        "scope": "Reference-program compatibility audit; not an NRA synthesis accuracy result.",
    }


if __name__ == "__main__":
    import re
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit_robustfill_test_data(args.data_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("problems", "exact_programs", "parse_errors", "runtime_mismatch_problems")}, indent=2))
