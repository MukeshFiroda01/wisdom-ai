import pytest

from research.nra_event.compare_independent_reproduction import compare_reports


def _report(reference=100.0, reproduced=120.0):
    return {
        "independent_group": {
            "organization": "External Research Lab",
            "public_contact_or_domain": "research.example.org",
            "independence_attestation": "No author affiliation or author assistance in execution.",
        },
        "reference": {
            "commit": "a" * 40,
            "artifact_sha256": "b" * 64,
            "primary_metric": "exact_task_rate",
            "value": reference,
        },
        "reproduction": {
            "commit": "a" * 40,
            "artifact_sha256": "c" * 64,
            "primary_metric": "exact_task_rate",
            "value": reproduced,
        },
        "relative_tolerance": 0.20,
    }


def test_external_reproduction_accepts_exact_twenty_percent_boundary_but_not_claiming_authentication():
    result = compare_reports(_report())
    assert result["valid"]
    assert result["numerical_pass"]
    assert result["relative_difference"] == pytest.approx(0.20)
    assert result["independence_status"] == "declared_not_authenticated"
    assert not result["g7_pass"]


def test_external_reproduction_rejects_metric_mismatch_and_over_tolerance():
    report = _report(reproduced=120.01)
    report["reproduction"]["primary_metric"] = "different_metric"
    result = compare_reports(report)
    assert not result["valid"]
    assert not result["numerical_pass"]
    assert any("primary_metric" in error for error in result["errors"])


def test_external_reproduction_rejects_zero_reference_and_relaxed_tolerance():
    report = _report(reference=0.0, reproduced=0.0)
    report["relative_tolerance"] = 0.50
    result = compare_reports(report)
    assert not result["valid"]
    assert any("non-zero" in error for error in result["errors"])
    assert any("20%" in error for error in result["errors"])


def test_external_reproduction_requires_independence_declaration():
    report = _report()
    del report["independent_group"]["independence_attestation"]
    result = compare_reports(report)
    assert not result["valid"]
    assert not result["g7_pass"]
