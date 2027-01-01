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


class _DuplicateJSONKeyError(ValueError):
    """Raised when a JSON object repeats a key."""


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateJSONKeyError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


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
        manifest = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_unique_json_object,
        )
    except (OSError, json.JSONDecodeError, _DuplicateJSONKeyError) as exc:
        return [f"cannot read valid JSON manifest: {exc}"]
    if not isinstance(manifest, dict):
        return ["manifest root must be an object"]

    errors: list[str] = []
    try:
        root = path.parent.resolve()
    except (OSError, RuntimeError, TypeError, ValueError):
        return ["manifest directory could not be resolved"]

    required = (
        "schema_version", "gate", "repository", "code_commit",
        "dataset", "protocol", "environment", "artifacts",
    )
    for key in required:
        if key not in manifest:
            errors.append(f"missing required field: {key}")
    if errors:
        return errors

    if type(manifest["schema_version"]) is not int or manifest["schema_version"] not in {1, 2}:
        errors.append("schema_version must equal 1 or 2")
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
            if manifest.get("schema_version") == 2:
                generator_sha = dataset.get("generator_sha256")
                if not isinstance(generator_sha, str) or not _SHA256.fullmatch(generator_sha):
                    errors.append("schema_version 2 synthetic dataset requires a 64-character generator_sha256")
                else:
                    generator_path = dataset.get("generator_path")
                    if _is_nonempty_string(generator_path):
                        generator_target = None
                        try:
                            generator_target = (root / generator_path).resolve()
                        except (OSError, RuntimeError, TypeError, ValueError):
                            errors.append("dataset.generator_path could not be resolved")
                        if generator_target is not None:
                            if generator_target != root and root not in generator_target.parents:
                                errors.append("dataset.generator_path escapes the manifest directory")
                            elif not generator_target.is_file():
                                errors.append("dataset.generator_path does not exist")
                            else:
                                try:
                                    actual_generator_sha = _sha256(generator_target)
                                except OSError:
                                    errors.append("dataset.generator_path could not be read")
                                else:
                                    if actual_generator_sha != generator_sha:
                                        errors.append("dataset.generator_sha256 mismatch")
                        listed = any(
                            isinstance(item, dict)
                            and item.get("path") == generator_path
                            and item.get("sha256") == generator_sha
                            for item in (manifest.get("artifacts") if isinstance(manifest.get("artifacts"), list) else [])
                        )
                        if not listed:
                            errors.append("synthetic generator source must be listed in artifacts with the same checksum")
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

    if manifest.get("schema_version") == 2:
        execution = manifest.get("execution")
        if not isinstance(execution, dict):
            errors.append("schema_version 2 requires an execution object")
        else:
            command = execution.get("command")
            if (
                not isinstance(command, list) or not command
                or any(not _is_nonempty_string(part) for part in command)
            ):
                errors.append("execution.command must be a non-empty argv list of strings")
            if not _is_nonempty_string(execution.get("working_directory")):
                errors.append("execution.working_directory must be non-empty")
            image_digest = execution.get("container_image_digest")
            if not isinstance(image_digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", image_digest):
                errors.append("execution.container_image_digest must be an immutable sha256 OCI digest")
            implementation = execution.get("python_implementation")
            if not _is_nonempty_string(implementation):
                errors.append("execution.python_implementation must be non-empty")
            thread_env = execution.get("thread_environment")
            required_threads = {"OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"}
            if not isinstance(thread_env, dict) or not required_threads.issubset(thread_env):
                errors.append("execution.thread_environment must pin OMP, OpenBLAS, MKL, and NumExpr thread counts")
            elif any(
                not isinstance(thread_env.get(key), str)
                or not thread_env[key].isdigit()
                or int(thread_env[key]) < 1
                for key in required_threads
            ):
                errors.append("execution.thread_environment values must be positive integer strings")
            hardware = execution.get("hardware")
            if not isinstance(hardware, dict):
                errors.append("execution.hardware must be an object")
            else:
                for key in ("cpu_model", "architecture", "kernel"):
                    if not _is_nonempty_string(hardware.get(key)):
                        errors.append(f"execution.hardware.{key} must be non-empty")
                if type(hardware.get("logical_cpu_count")) is not int or hardware["logical_cpu_count"] < 1:
                    errors.append("execution.hardware.logical_cpu_count must be a positive integer")
            lock = execution.get("dependency_lock")
            if not isinstance(lock, dict):
                errors.append("execution.dependency_lock must be an object")
            else:
                lock_path = lock.get("path")
                lock_sha = lock.get("sha256")
                if not _is_nonempty_string(lock_path):
                    errors.append("execution.dependency_lock.path must be non-empty")
                if not isinstance(lock_sha, str) or not _SHA256.fullmatch(lock_sha):
                    errors.append("execution.dependency_lock.sha256 must be a 64-character lowercase SHA-256")

    artifacts = manifest["artifacts"]
    if not isinstance(artifacts, list) or not artifacts:
        errors.append("artifacts must be a non-empty list")
    else:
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
            try:
                target = (root / relative).resolve()
            except (OSError, RuntimeError, TypeError, ValueError):
                errors.append(f"{prefix}.path could not be resolved")
                continue
            if target != root and root not in target.parents:
                errors.append(f"{prefix}.path escapes the manifest directory")
                continue
            if not target.is_file():
                errors.append(f"{prefix}.path does not exist: {relative}")
                continue
            try:
                actual = _sha256(target)
            except OSError:
                errors.append(f"{prefix}.path could not be read: {relative}")
                continue
            if actual != expected:
                errors.append(f"{prefix}.sha256 mismatch for {relative}")

    if manifest.get("schema_version") == 2:
        execution = manifest.get("execution")
        lock = execution.get("dependency_lock") if isinstance(execution, dict) else None
        if isinstance(lock, dict) and _is_nonempty_string(lock.get("path")) and isinstance(lock.get("sha256"), str) and _SHA256.fullmatch(lock["sha256"]):
            try:
                lock_target = (root / lock["path"]).resolve()
            except (OSError, RuntimeError, TypeError, ValueError):
                lock_target = None
                errors.append("execution.dependency_lock.path could not be resolved")
            if lock_target is not None:
                if lock_target != root and root not in lock_target.parents:
                    errors.append("execution.dependency_lock.path escapes the manifest directory")
                elif not lock_target.is_file():
                    errors.append("execution.dependency_lock.path does not exist")
                else:
                    try:
                        lock_actual = _sha256(lock_target)
                    except OSError:
                        errors.append("execution.dependency_lock.path could not be read")
                    else:
                        if lock_actual != lock["sha256"]:
                            errors.append("execution.dependency_lock.sha256 mismatch")
            listed = any(
                isinstance(item, dict)
                and item.get("path") == lock.get("path")
                and item.get("sha256") == lock.get("sha256")
                for item in (artifacts if isinstance(artifacts, list) else [])
            )
            if not listed:
                errors.append("execution.dependency_lock must also be listed in artifacts with the same checksum")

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
