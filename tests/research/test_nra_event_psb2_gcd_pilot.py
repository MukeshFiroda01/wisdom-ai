from __future__ import annotations

import math

import pytest

from research.nra_event.benchmark_psb2_gcd_pilot import _gcd_example, run


@pytest.mark.parametrize(
    "row, expected",
    [
        ({"input1": 12, "input2": 8, "output1": 4}, (12, 8, 4)),
        ({"input1": -12, "input2": 8, "output1": 4}, (-12, 8, 4)),
        ({"input1": 0, "input2": 0, "output1": 0}, (0, 0, 0)),
    ],
)
def test_psb2_gcd_row_is_strict_and_checks_reference(row, expected):
    assert _gcd_example(row) == expected


def test_psb2_gcd_row_rejects_missing_or_non_integer_fields():
    with pytest.raises(ValueError, match="missing required fields"):
        _gcd_example({"input1": 2, "output1": 2})
    with pytest.raises(TypeError, match="must be integers"):
        _gcd_example({"input1": True, "input2": 2, "output1": 1})
    with pytest.raises(TypeError, match="must be integers"):
        _gcd_example({"input1": 2, "input2": 2.0, "output1": 2})
    with pytest.raises(ValueError, match="disagrees"):
        _gcd_example({"input1": 12, "input2": 8, "output1": 3})


def test_psb2_gcd_pilot_reports_scope_and_split_integrity(monkeypatch, tmp_path):
    from research.nra_event import benchmark_psb2_gcd_pilot as pilot

    class Split:
        train = (
            {"input1": 12, "input2": 8, "output1": 4},
            {"input1": 21, "input2": 14, "output1": 7},
        )
        test = (
            {"input1": 35, "input2": 15, "output1": 5},
            {"input1": 0, "input2": 0, "output1": 0},
        )
        dataset_version = "1.0.1"
        dataset_license = "MIT"
        dataset_doi = "10.5281/zenodo.5084812"
        edge_sha256 = "a" * 64
        random_sha256 = "b" * 64
        random_duplicate_rows_excluded_count = 0
        edge_random_overlap_excluded_count = 0

    class Result:
        program = object()
        program_text = "test-program"
        programs_examined = 12

        @staticmethod
        def apply(a, b, max_steps):
            return math.gcd(a, b)

    monkeypatch.setattr(pilot, "load_psb2_split", lambda *args, **kwargs: Split())
    monkeypatch.setattr(pilot, "synthesize_single_loop_integer", lambda *args, **kwargs: Result())
    report = run(cache_dir=tmp_path, n_train=2, n_test=2)
    assert report["protocol"]["train_test_input_overlap"] == 0
    assert report["synthesis"]["exact_accuracy"] == 1.0
    assert report["conventional_reference"]["exact_matches_to_PSB2_labels"] == 2
    assert report["conventional_reference"]["wall_ms"] >= 0.0
    assert report["synthesis"]["evaluation_wall_ms"] >= 0.0
    assert report["synthesis"]["evaluation_cpu_ms"] >= 0.0
    assert report["synthesis"]["evaluation_peak_python_bytes"] >= 0
    assert report["protocol"]["dataset_license"] == "MIT"
    assert report["source_files"]["edge_jsonl_url"] == "https://psb2-datasets.s3.amazonaws.com/PSB2/datasets/gcd/gcd-edge.json"
    assert report["source_files"]["random_jsonl_url"] == "https://psb2-datasets.s3.amazonaws.com/PSB2/datasets/gcd/gcd-random.json"
    assert report["scope_warning"].startswith("One PSB2 problem family")
