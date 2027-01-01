"""Tests for the G7 evidence-manifest validator."""
from __future__ import annotations

import hashlib
import json

import pytest

from research.nra_event.validate_reproduction_manifest import validate_manifest


def _write_valid_manifest(tmp_path):
    artifact = tmp_path / "raw-results.json"
    artifact.write_text('{"tasks": 10}\n', encoding="utf-8")
    generator = tmp_path / "generator.py"
    generator.write_text("def generate(seed): return seed + 1\n", encoding="utf-8")
    lock = tmp_path / "requirements.lock"
    lock.write_text("numpy==2.4.6\nscipy==1.17.1\n", encoding="utf-8")
    manifest = {
        "schema_version": 2,
        "gate": "G1",
        "repository": "MukeshFiroda01/wisdom-ai",
        "code_commit": "a" * 40,
        "dataset": {
            "kind": "synthetic",
            "generator_path": "generator.py",
            "generator_commit": "b" * 40,
            "generator_sha256": hashlib.sha256(generator.read_bytes()).hexdigest(),
        },
        "protocol": {
            "seeds": [11, 22, 33],
            "sample_counts": {"train": 100, "validation": 100, "test": 200},
            "split_description": "Independent seeded train, validation and test streams.",
            "leakage_checks": ["No exact input overlap", "No test labels in selection"],
            "metrics": ["exact_accuracy", "false_acceptance_rate"],
            "baselines": ["global_affine", "smooth_polynomial"],
            "thresholds": {"minimum_accuracy": 0.99, "maximum_false_discovery": 0.01},
        },
        "environment": {
            "python": "3.12.1",
            "os": "Ubuntu 24.04",
            "cpu": "AMD EPYC",
            "numpy": "2.4.6",
            "scipy": "1.17.1",
            "blas": "OpenBLAS 0.3.31",
        },
        "execution": {
            "command": ["python", "-m", "research.nra_event.benchmark_example", "--output", "results.json"],
            "working_directory": ".",
            "container_image_digest": "sha256:" + "c" * 64,
            "python_implementation": "CPython",
            "thread_environment": {
                "OMP_NUM_THREADS": "1",
                "OPENBLAS_NUM_THREADS": "1",
                "MKL_NUM_THREADS": "1",
                "NUMEXPR_NUM_THREADS": "1",
            },
            "hardware": {
                "cpu_model": "AMD EPYC 7763",
                "logical_cpu_count": 4,
                "architecture": "x86_64",
                "kernel": "Linux 7.0.0",
            },
            "dependency_lock": {
                "path": "requirements.lock",
                "sha256": hashlib.sha256(lock.read_bytes()).hexdigest(),
            },
        },
        "artifacts": [
            {
                "path": "generator.py",
                "sha256": hashlib.sha256(generator.read_bytes()).hexdigest(),
            },
            {
                "path": "raw-results.json",
                "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
            },
            {
                "path": "requirements.lock",
                "sha256": hashlib.sha256(lock.read_bytes()).hexdigest(),
            },
        ],
    }
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return manifest_path, manifest, artifact


def test_valid_synthetic_manifest_and_artifact_checksum(tmp_path):
    manifest_path, _, _ = _write_valid_manifest(tmp_path)

    assert validate_manifest(manifest_path) == []


def test_manifest_detects_artifact_checksum_mismatch(tmp_path):
    manifest_path, _, artifact = _write_valid_manifest(tmp_path)
    artifact.write_text('{"tasks": 11}\n', encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("sha256 mismatch" in error for error in errors)


def test_manifest_rejects_duplicate_seeds_and_missing_blas_metadata(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["protocol"]["seeds"] = [11, 11]
    del manifest["environment"]["blas"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("unique integers" in error for error in errors)
    assert any("environment.blas" in error for error in errors)


def test_manifest_rejects_artifact_path_escape(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["artifacts"][0]["path"] = "../outside.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("escapes the manifest directory" in error for error in errors)


def test_external_dataset_requires_version_license_and_checksum(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["dataset"] = {"kind": "external", "source_url": "https://example.org/data"}
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("version" in error for error in errors)
    assert any("license" in error for error in errors)
    assert any("sha256" in error for error in errors)


def test_manifest_rejects_absolute_artifact_path(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["artifacts"][0]["path"] = str((tmp_path.parent / "outside.json").resolve())
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("escapes the manifest directory" in error for error in errors)


def test_manifest_rejects_symlink_artifact_escape(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    outside = tmp_path.parent / "outside-artifact.json"
    outside.write_text('{"external": true}\n', encoding="utf-8")
    link = tmp_path / "linked-artifact.json"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this platform")
    manifest["artifacts"][0]["path"] = link.name
    manifest["artifacts"][0]["sha256"] = hashlib.sha256(outside.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("escapes the manifest directory" in error for error in errors)

def test_external_dataset_rejects_placeholder_license(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["dataset"] = {
        "kind": "external",
        "source_url": "https://example.org/data",
        "version": "1.0",
        "license": "TBD",
        "sha256": "c" * 64,
    }
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("actual license or rights statement" in error for error in errors)


@pytest.mark.parametrize("threshold", [True, "0.99", float("nan"), float("inf")])
def test_manifest_rejects_non_numeric_or_non_finite_thresholds(tmp_path, threshold):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["protocol"]["thresholds"]["minimum_accuracy"] = threshold
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("finite numeric value" in error for error in errors)


def test_manifest_rejects_boolean_schema_version(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["schema_version"] = True
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("schema_version must equal 1" in error for error in errors)


def test_manifest_accepts_large_finite_integer_threshold_without_overflow(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["protocol"]["thresholds"]["large_integer_probe"] = 10 ** 1000
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert errors == []



def test_schema_v2_rejects_unpinned_threads_and_dependency_lock_tampering(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    del manifest["execution"]["thread_environment"]["OPENBLAS_NUM_THREADS"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    errors = validate_manifest(manifest_path)
    assert any("thread_environment" in error for error in errors)

    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["execution"]["thread_environment"]["OPENBLAS_NUM_THREADS"] = "auto"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    errors = validate_manifest(manifest_path)
    assert any("positive integer strings" in error for error in errors)

    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    lock = tmp_path / "requirements.lock"
    lock.write_text("numpy==2.4.7\\n", encoding="utf-8")
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    errors = validate_manifest(manifest_path)
    assert any("dependency_lock.sha256 mismatch" in error for error in errors)


def test_schema_v1_remains_backward_compatible(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["schema_version"] = 1
    manifest.pop("execution")
    manifest["artifacts"] = manifest["artifacts"][:1]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    assert validate_manifest(manifest_path) == []


def test_manifest_rejects_duplicate_json_keys(tmp_path):
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        '{"schema_version": 2, "schema_version": 1}',
        encoding="utf-8",
    )

    errors = validate_manifest(manifest_path)

    assert len(errors) == 1
    assert "duplicate JSON object key" in errors[0]


def test_schema_v2_synthetic_manifest_verifies_generator_source_checksum(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    generator = tmp_path / "generator.py"
    generator.write_text("def generate(seed): return seed + 2\\n", encoding="utf-8")
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("generator_sha256 mismatch" in error for error in errors)


def test_schema_v2_synthetic_manifest_rejects_generator_path_escape(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    outside = tmp_path.parent / "outside-generator.py"
    outside.write_text("def generate(seed): return seed\\n", encoding="utf-8")
    manifest["dataset"]["generator_path"] = "../outside-generator.py"
    manifest["dataset"]["generator_sha256"] = hashlib.sha256(outside.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("dataset.generator_path escapes" in error for error in errors)


def test_schema_v2_synthetic_manifest_requires_generator_in_artifacts(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["artifacts"] = [
        item for item in manifest["artifacts"] if item["path"] != "generator.py"
    ]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("generator source must be listed" in error for error in errors)


def test_schema_v2_synthetic_manifest_reports_missing_generator_path_without_crashing(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    del manifest["dataset"]["generator_path"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("generator_path" in error for error in errors)


def test_schema_v2_synthetic_manifest_reports_unresolvable_generator_path(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["dataset"]["generator_path"] = "bad\u0000path.py"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("generator_path could not be resolved" in error for error in errors)


def test_schema_v2_synthetic_manifest_rejects_generator_symlink_escape(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    outside = tmp_path.parent / "outside-generator-symlink.py"
    outside.write_text("def generate(seed): return seed\n", encoding="utf-8")
    link = tmp_path / "linked-generator.py"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this platform")
    digest = hashlib.sha256(outside.read_bytes()).hexdigest()
    manifest["dataset"]["generator_path"] = link.name
    manifest["dataset"]["generator_sha256"] = digest
    manifest["artifacts"] = [
        item for item in manifest["artifacts"] if item["path"] != "generator.py"
    ] + [{"path": link.name, "sha256": digest}]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("generator_path escapes" in error for error in errors)

def test_schema_v2_synthetic_manifest_reports_non_string_generator_path_without_crashing(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["dataset"]["generator_path"] = 123
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("generator_path" in error for error in errors)

def test_manifest_reports_unresolvable_artifact_path_without_crashing(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["artifacts"][0]["path"] = "bad\u0000artifact.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("artifacts[0].path could not be resolved" in error for error in errors)


def test_schema_v2_reports_unresolvable_dependency_lock_path_without_crashing(tmp_path):
    manifest_path, manifest, _ = _write_valid_manifest(tmp_path)
    manifest["execution"]["dependency_lock"]["path"] = "bad\u0000lock.txt"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    errors = validate_manifest(manifest_path)

    assert any("dependency_lock.path could not be resolved" in error for error in errors)




def test_manifest_directory_resolution_errors_are_reported_without_crashing(tmp_path, monkeypatch):
    from pathlib import Path

    manifest_path, _, _ = _write_valid_manifest(tmp_path)
    original_resolve = Path.resolve

    def fail_manifest_parent(self, *args, **kwargs):
        if self == tmp_path:
            raise RuntimeError("symlink loop")
        return original_resolve(self, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", fail_manifest_parent)

    errors = validate_manifest(manifest_path)

    assert errors == ["manifest directory could not be resolved"]
