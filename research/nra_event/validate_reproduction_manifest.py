"""Validate provenance and reproducibility metadata for NRA gate artifacts."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_ENVIRONMENT_FIELDS = ("python", "os", "cpu", "numpy", "scipy", "blas")
_PLACEHOLDER_LICENSES = {"", "unknown", "unspecified", "tbd", "to be determined", "n/a", "na", "none"}


def _is_nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_manifest(manifest_path: str | Path) -> list[str]:
    """Return all reproducibility-manifest validation errors."""
    path = Path(manifest_path)
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot read valid JSON manifest: {exc}"]
    if not isinstance(manifest, dict):
        return ["manifest root must be an object"]

    errors: list[str] = []
    required = (
        "schema_version", "gate", "repository", "code_commit",
        "dataset", "protocol", "environment", "artifacts",
    )
    for key in required:
        if key not in manifest:
            errors.append(f"missing required field: {key}")
    if errors:
        return errors

    if type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1:
        errors.append("schema_version must equal 1")
    if not isinstance(manifest["gate"], str) or manifest["gate"] not in {f"G{i}" for i in range(1, 8)}:
        errors.append("gate must be one of G1 through G7")
    if not _is_nonempty_string(manifest["repository"]):
        errors.append("repository must be a non-empty string")
    if not isinstance(manifest["code_commit"], str) or not _COMMIT.fullmatch(manifest["code_commit"]):
        errors.append("code_commit must be a 40-character lowercase git SHA")

    dataset = manifest["dataset"]
    if not isinstance(dataset, dict):
        errors.append("dataset must be an object")
    else:
        kind = dataset.get("kind")
        if kind == "synthetic":
            if not _is_nonempty_string(dataset.get("generator_path")):
                errors.append("synthetic dataset requires generator_path")
            if not isinstance(dataset.get("generator_commit"), str) or not _COMMIT.fullmatch(dataset.get("generator_commit", "")):
                errors.append("synthetic dataset requires a 40-character generator_commit")
        elif kind == "external":
            for key in ("source_url", "version", "license"):
                if not _is_nonempty_string(dataset.get(key)):
                    errors.append(f"external dataset requires non-empty {key}")
            license_value = dataset.get("license")
            if isinstance(license_value, str) and license_value.strip().casefold() in _PLACEHOLDER_LICENSES:
                errors.append("external dataset license must identify an actual license or rights statement")
            if not isinstance(dataset.get("sha256"), str) or not _SHA256.fullmatch(dataset.get("sha256", "")):
                errors.append("external dataset requires a 64-character sha256")
        else:
            errors.append("dataset.kind must be synthetic or external")

    protocol = manifest["protocol"]
    if not isinstance(protocol, dict):
        errors.append("protocol must be an object")
    else:
        seeds = protocol.get("seeds")
        if (
            not isinstance(seeds, list) or not seeds
            or any(type(seed) is not int for seed in seeds)
            or len(seeds) != len(set(seeds))
        ):
            errors.append("protocol.seeds must be a non-empty list of unique integers")
        counts = protocol.get("sample_counts")
        if not isinstance(counts, dict) or any(
            type(counts.get(key)) is not int or counts[key] < 1
            for key in ("train", "validation", "test")
        ):
            errors.append("protocol.sample_counts must contain positive train, validation, and test integers")
        if not _is_nonempty_string(protocol.get("split_description")):
            errors.append("protocol.split_description must be non-empty")
        for key in ("leakage_checks", "metrics", "baselines"):
            value = protocol.get(key)
            if not isinstance(value, list) or not value or any(not _is_nonempty_string(item) for item in value):
                errors.append(f"protocol.{key} must be a non-empty list of strings")
        thresholds = protocol.get("thresholds")
        if not isinstance(thresholds, dict) or not thresholds:
            errors.append("protocol.thresholds must be a non-empty object")
        else:
            for name, value in thresholds.items():
                if not _is_nonempty_string(name):
                    errors.append("protocol.threshold names must be non-empty strings")
                    continue
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or (isinstance(value, float) and not math.isfinite(value))
                ):
                    errors.append(f"protocol.thresholds.{name} must be a finite numeric value")

    environment = manifest["environment"]
    if not isinstance(environment, dict):
        errors.append("environment must be an object")
    else:
        for key in _ENVIRONMENT_FIELDS:
            if not _is_nonempty_string(environment.get(key)):
                errors.append(f"environment.{key} must be non-empty")

    artifacts = manifest["artifacts"]
    if not isinstance(artifacts, list) or not artifacts:
        errors.append("artifacts must be a non-empty list")
    else:
        root = path.parent.resolve()
        for index, artifact in enumerate(artifacts):
            prefix = f"artifacts[{index}]"
            if not isinstance(artifact, dict):
                errors.append(f"{prefix} must be an object")
                continue
            relative = artifact.get("path")
            expected = artifact.get("sha256")
            if not _is_nonempty_string(relative):
                errors.append(f"{prefix}.path must be non-empty")
                continue
            if not isinstance(expected, str) or not _SHA256.fullmatch(expected):
                errors.append(f"{prefix}.sha256 must be a 64-character lowercase SHA-256")
                continue
            target = (root / relative).resolve()
            if target != root and root not in target.parents:
                errors.append(f"{prefix}.path escapes the manifest directory")
                continue
            if not target.is_file():
                errors.append(f"{prefix}.path does not exist: {relative}")
                continue
            actual = _sha256(target)
            if actual != expected:
                errors.append(f"{prefix}.sha256 mismatch for {relative}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    errors = validate_manifest(args.manifest)
    print(json.dumps({"valid": not errors, "errors": errors}, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
