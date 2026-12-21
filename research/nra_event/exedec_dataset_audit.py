"""Audit pinned ExeDec JSONL benchmark files without executing reference programs.

The upstream data are used as external evaluation inputs only. This module never
executes or evaluates program strings from the dataset.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

UPSTREAM_COMMIT = "ef046ce2cc3fcd024e32f5dfe00e69700dac82ed"
DOMAINS = ("deepcoder", "robustfill")
SPLITS = (
    "NONE",
    "LENGTH_GENERALIZATION",
    "COMPOSE_DIFFERENT_CONCEPTS",
    "SWITCH_CONCEPT_ORDER",
    "COMPOSE_NEW_OP",
    "ADD_OP_FUNCTIONALITY",
)
COLLECTIONS = ("test_data", "llm_data")
ASSIGNMENT = re.compile(r"\bx\d+\s*=\s*([^|]+)")


def _example_count(inputs, domain: str) -> int:
    if domain == "deepcoder" and isinstance(inputs, dict):
        if not inputs:
            raise ValueError("DeepCoder inputs mapping must not be empty")
        lengths = []
        for values in inputs.values():
            if not isinstance(values, list):
                raise ValueError("DeepCoder input columns must be lists")
            lengths.append(len(values))
        if len(set(lengths)) != 1:
            raise ValueError("DeepCoder input columns have inconsistent lengths")
        return lengths[0]
    if isinstance(inputs, list):
        if not all(isinstance(value, str) for value in inputs):
            raise ValueError("list-form inputs must contain strings")
        return len(inputs)
    if domain == "deepcoder":
        raise ValueError("DeepCoder inputs must be a mapping or list of strings")
    if domain == "robustfill":
        raise ValueError("RobustFill inputs must be a list of strings")
    raise ValueError(f"unknown domain: {domain}")


def _validate_problem(problem: dict, domain: str) -> int:
    if not isinstance(problem, dict):
        raise ValueError("problem must be an object")
    if "inputs" not in problem or "outputs" not in problem:
        raise ValueError("problem must contain inputs and outputs")
    count = _example_count(problem["inputs"], domain)
    outputs = problem["outputs"]
    if not isinstance(outputs, list) or len(outputs) != count:
        raise ValueError("output count must match input example count")
    if not isinstance(problem.get("program"), str) or not problem["program"].strip():
        raise ValueError("reference program must be a non-empty string")
    return count


def _deepcoder_depth(program: str) -> int | None:
    statements = ASSIGNMENT.findall(program)
    if not statements:
        return None
    return sum(statement.strip() != "INPUT" for statement in statements)


def audit_file(path: Path, collection: str, domain: str, split: str) -> dict:
    if collection not in COLLECTIONS or domain not in DOMAINS or split not in SPLITS:
        raise ValueError("unsupported ExeDec collection/domain/split")
    raw = path.read_bytes()
    records = []
    for line_number, line in enumerate(raw.decode("utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid JSONL") from exc
    if not records:
        raise ValueError(f"{path}: empty dataset")
    indices = [row.get("index") for row in records]
    if any(not isinstance(index, int) for index in indices):
        raise ValueError("every record index must be an integer")
    if len(set(indices)) != len(indices):
        raise ValueError("duplicate record indices")
    if sorted(indices) != list(range(len(records))):
        raise ValueError("record indices must be contiguous from zero")

    depths = []
    example_counts = []
    for row in records:
        if collection == "test_data":
            example_counts.append(_validate_problem(row, domain))
            if domain == "deepcoder":
                depth = _deepcoder_depth(row["program"])
                if depth is not None:
                    depths.append(depth)
        else:
            problem = row.get("test_problem")
            example_counts.append(_validate_problem(problem, domain))
            shots = row.get("few_shot_examples")
            if not isinstance(shots, list) or len(shots) != 4:
                raise ValueError("each LLM record must contain exactly four few-shot examples")
            for shot in shots:
                _validate_problem(shot, domain)
            if domain == "deepcoder":
                depth = _deepcoder_depth(problem["program"])
                if depth is not None:
                    depths.append(depth)

    return {
        "collection": collection,
        "domain": domain,
        "split": split,
        "record_count": len(records),
        "input_examples_per_problem_min": min(example_counts),
        "input_examples_per_problem_max": max(example_counts),
        "deepcoder_reference_operation_depth_mean": (
            sum(depths) / len(depths) if depths else None
        ),
        "deepcoder_reference_operation_depth_max": max(depths) if depths else None,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "source_commit": UPSTREAM_COMMIT,
        "source_path": f"data/{collection}/{domain}/{split}.jsonl",
    }


def audit_root(data_root: Path) -> dict:
    results = []
    for collection in COLLECTIONS:
        for domain in DOMAINS:
            for split in SPLITS:
                path = data_root / collection / domain / f"{split}.jsonl"
                results.append(audit_file(path, collection, domain, split))
    return {
        "source": "google-deepmind/exedec",
        "source_commit": UPSTREAM_COMMIT,
        "license": {
            "code": "Apache-2.0",
            "datasets": "CC-BY-4.0",
        },
        "collections": list(COLLECTIONS),
        "domains": list(DOMAINS),
        "splits": list(SPLITS),
        "files_audited": len(results),
        "total_records": sum(row["record_count"] for row in results),
        "results": results,
        "safety": "Reference program strings are treated as data; no exec/eval is used.",
        "scope": "Dataset provenance/schema/count audit only; no NRA solver performance is measured.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit_root(args.data_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("files_audited", "total_records", "source_commit")}, indent=2))
