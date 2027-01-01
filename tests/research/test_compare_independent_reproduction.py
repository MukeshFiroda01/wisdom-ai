import hashlib
import json

import pytest

from research.nra_event.compare_independent_reproduction import compare_reports


def _report(tmp_path, reference=100.0, reproduced=120.0):
    reference_bytes = (json.dumps({"summary": {"exact_task_rate": reference}}) + "\n").encode()
    reproduction_bytes = (json.dumps({"summary": {"exact_task_rate": reproduced}}) + "\n").encode()
    (tmp_path / "reference.json").write_bytes(reference_bytes)
    (tmp_path / "reproduction.json").write_bytes(reproduction_bytes)
    return {
        "independent_group": {
            "organization": "External Research Lab",
            "public_contact_or_domain": "research.example.org",
            "independence_attestation": "No author affiliation or author assistance in execution.",
        },
        "reference": {
            "commit": "a" * 40,
            "artifact_sha256": hashlib.sha256(reference_bytes).hexdigest(),
            "artifact_path": "reference.json",
            "primary_metric": "exact_task_rate",
            "metric_json_pointer": "/summary/exact_task_rate",
            "value": reference,
        },
        "reproduction": {
            "commit": "a" * 40,
            "artifact_sha256": hashlib.sha256(reproduction_bytes).hexdigest(),
            "artifact_path": "reproduction.json",
            "primary_metric": "exact_task_rate",
            "metric_json_pointer": "/summary/exact_task_rate",
            "value": reproduced,
        },
        "relative_tolerance": 0.20,
    }


def test_external_reproduction_accepts_exact_twenty_percent_boundary_but_not_claiming_authentication(tmp_path):
    result = compare_reports(_report(tmp_path), tmp_path)
    assert result["valid"]
    assert result["numerical_pass"]
    assert result["relative_difference"] == pytest.approx(0.20)
    assert result["independence_status"] == "declared_not_authenticated"
    assert not result["g7_pass"]


def test_external_reproduction_rejects_metric_mismatch_and_over_tolerance(tmp_path):
    report = _report(tmp_path, reproduced=120.01)
    report["reproduction"]["primary_metric"] = "different_metric"
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert not result["numerical_pass"]
    assert any("primary_metric" in error for error in result["errors"])


def test_external_reproduction_rejects_zero_reference_and_relaxed_tolerance(tmp_path):
    report = _report(tmp_path, reference=0.0, reproduced=0.0)
    report["relative_tolerance"] = 0.50
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert any("strictly positive" in error for error in result["errors"])
    assert any("20%" in error for error in result["errors"])


def test_external_reproduction_requires_independence_declaration(tmp_path):
    report = _report(tmp_path)
    del report["independent_group"]["independence_attestation"]
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert not result["g7_pass"]



def test_external_reproduction_verifies_artifact_bytes_and_distinct_paths(tmp_path):
    report = _report(tmp_path)
    (tmp_path / "reproduction.json").write_text('{"tampered": true}', encoding="utf-8")
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert any("does not match artifact bytes" in error for error in result["errors"])

    report = _report(tmp_path)
    report["reproduction"]["artifact_path"] = report["reference"]["artifact_path"]
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert any("distinct raw artifact files" in error for error in result["errors"])


def test_external_reproduction_rejects_commit_mismatch_and_path_escape(tmp_path):
    report = _report(tmp_path)
    report["reproduction"]["commit"] = "d" * 40
    report["reproduction"]["artifact_path"] = "../outside.json"
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert any("same frozen source commit" in error for error in result["errors"])
    assert any("escapes the report directory" in error for error in result["errors"])



def test_external_reproduction_rejects_distinct_names_resolving_to_same_file(tmp_path):
    report = _report(tmp_path)
    (tmp_path / "sub").mkdir()
    report["reproduction"]["artifact_path"] = "sub/../reference.json"
    report["reproduction"]["artifact_sha256"] = report["reference"]["artifact_sha256"]
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert any("distinct raw artifact files" in error for error in result["errors"])


def test_external_reproduction_requires_artifact_bytes_to_be_available(tmp_path):
    report = _report(tmp_path)
    result = compare_reports(report)
    assert not result["valid"]
    assert any("cannot be verified without a report directory" in error for error in result["errors"])



def test_external_reproduction_binds_declared_metric_to_raw_json_value(tmp_path):
    report = _report(tmp_path)
    report["reproduction"]["value"] = 119.0
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert any("does not match the metric selected" in error for error in result["errors"])


def test_external_reproduction_rejects_missing_metric_json_pointer(tmp_path):
    report = _report(tmp_path)
    del report["reference"]["metric_json_pointer"]
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert any("metric_json_pointer" in error for error in result["errors"])

def test_external_reproduction_requires_metric_pointer_for_reproduction_artifact(tmp_path):
    report = _report(tmp_path)
    del report["reproduction"]["metric_json_pointer"]
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert any("reproduction.metric_json_pointer" in error for error in result["errors"])


def test_external_reproduction_rejects_negative_reference_for_relative_tolerance(tmp_path):
    report = _report(tmp_path, reference=-100.0, reproduced=-100.0)
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert not result["numerical_pass"]
    assert any("strictly positive" in error for error in result["errors"])


def test_external_reproduction_rejects_duplicate_json_keys_in_metric_artifact(tmp_path):
    report = _report(tmp_path)
    raw = b'{"summary":{"exact_task_rate":100,"exact_task_rate":100}}\\n'
    (tmp_path / "reference.json").write_bytes(raw)
    report["reference"]["artifact_sha256"] = hashlib.sha256(raw).hexdigest()
    result = compare_reports(report, tmp_path)
    assert not result["valid"]
    assert any("duplicate JSON object key" in error for error in result["errors"])


def test_json_pointer_rejects_invalid_escape_and_noncanonical_array_index():
    from research.nra_event.compare_independent_reproduction import _json_pointer_value

    with pytest.raises(ValueError, match="invalid JSON Pointer escape"):
        _json_pointer_value({"summary": {"x": 1}}, "/summary/~2")
    with pytest.raises(ValueError, match="does not resolve"):
        _json_pointer_value({"values": [1, 2]}, "/values/01")
