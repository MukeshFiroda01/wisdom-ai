import json

import pytest

from research.nra_event.exedec_dataset_audit import audit_file, audit_root


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_audits_deepcoder_test_data_without_executing_program(tmp_path):
    path = tmp_path / "test_data/deepcoder/NONE.jsonl"
    _write(path, [
        {
            "index": 0,
            "inputs": ["x0 = [ 1 2 ]", "x0 = [ 3 ]"],
            "outputs": ["[ 2 3 ]", "[ 4 ]"],
            "program": "x0 = INPUT | x1 = Map (+1) x0",
        }
    ])
    result = audit_file(path, "test_data", "deepcoder", "NONE")
    assert result["record_count"] == 1
    assert result["deepcoder_reference_operation_depth_mean"] == 1
    assert len(result["sha256"]) == 64


def test_audits_llm_data_and_requires_four_shot_examples(tmp_path):
    path = tmp_path / "llm_data/deepcoder/NONE.jsonl"
    problem = {
        "inputs": {"x0": [[1], [2]]},
        "outputs": [[2], [3]],
        "program": "x0 = INPUT | x1 = Map (+1) x0",
    }
    _write(path, [{
        "index": 0,
        "test_problem": problem,
        "few_shot_examples": [problem] * 4,
    }])
    result = audit_file(path, "llm_data", "deepcoder", "NONE")
    assert result["record_count"] == 1
    assert result["input_examples_per_problem_min"] == 2


def test_rejects_duplicate_indices(tmp_path):
    path = tmp_path / "test_data/robustfill/NONE.jsonl"
    row = {"index": 0, "inputs": ["a"], "outputs": ["b"], "program": "1 2|3"}
    _write(path, [row, row])
    with pytest.raises(ValueError, match="duplicate"):
        audit_file(path, "test_data", "robustfill", "NONE")


def test_rejects_mismatched_input_output_counts(tmp_path):
    path = tmp_path / "test_data/robustfill/NONE.jsonl"
    row = {"index": 0, "inputs": ["a", "b"], "outputs": ["c"], "program": "1 2|3"}
    _write(path, [row])
    with pytest.raises(ValueError, match="output count"):
        audit_file(path, "test_data", "robustfill", "NONE")


def test_audit_root_requires_all_24_pinned_files(tmp_path):
    for collection in ("test_data", "llm_data"):
        for domain in ("deepcoder", "robustfill"):
            for split in ("NONE", "LENGTH_GENERALIZATION", "COMPOSE_DIFFERENT_CONCEPTS",
                          "SWITCH_CONCEPT_ORDER", "COMPOSE_NEW_OP", "ADD_OP_FUNCTIONALITY"):
                if collection == "test_data":
                    row = {"index": 0, "inputs": ["x0 = [ 1 ]"], "outputs": ["[ 2 ]"],
                           "program": "x0 = INPUT | x1 = Map (+1) x0"}
                else:
                    problem = {"inputs": {"x0": [[1]]}, "outputs": [[2]],
                               "program": "x0 = INPUT | x1 = Map (+1) x0"}
                    if domain == "robustfill":
                        problem = {"inputs": ["a"], "outputs": ["b"], "program": "1|2"}
                    row = {"index": 0, "test_problem": problem,
                           "few_shot_examples": [problem] * 4}
                _write(tmp_path / collection / domain / f"{split}.jsonl", [row])
    result = audit_root(tmp_path)
    assert result["files_audited"] == 24
    assert result["total_records"] == 24
