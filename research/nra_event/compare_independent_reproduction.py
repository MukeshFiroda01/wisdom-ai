"""Compare an external group's locked primary metric with the author-run result.

This checks numerical tolerance and provenance fields. It cannot authenticate
that the submitting organization is genuinely independent; that requires
human verification of the group's affiliation and execution records.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any


class _DuplicateJSONKeyError(ValueError):
    """Reject ambiguous JSON artifacts containing duplicate object keys."""


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateJSONKeyError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json_pointer_value(document: Any, pointer: str) -> Any:
    if not isinstance(pointer, str) or not pointer.startswith("/") or pointer == "/":
        raise ValueError("metric_json_pointer must be a non-root JSON Pointer")
    current = document
    for raw_part in pointer[1:].split("/"):
        if re.search(r"~(?![01])", raw_part):
            raise ValueError("metric_json_pointer contains an invalid JSON Pointer escape")
        part = raw_part.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and (part == "0" or (part.isdigit() and not part.startswith("0"))):
            index = int(part)
            if index >= len(current):
                raise ValueError("metric_json_pointer array index is out of range")
            current = current[index]
        else:
            raise ValueError("metric_json_pointer does not resolve in the artifact JSON")
    return current


def compare_reports(report: dict[str, Any], report_dir: Path | None = None) -> dict[str, Any]:
    errors: list[str] = []
    resolved_artifact_paths: dict[str, Path] = {}
    group = report.get("independent_group")
    if not isinstance(group, dict):
        errors.append("independent_group must be an object")
    else:
        for key in ("organization", "public_contact_or_domain", "independence_attestation"):
            if not isinstance(group.get(key), str) or not group[key].strip():
                errors.append(f"independent_group.{key} must be non-empty")

    reference = report.get("reference")
    reproduction = report.get("reproduction")
    if not isinstance(reference, dict) or not isinstance(reproduction, dict):
        return {"valid": False, "errors": errors + ["reference and reproduction must be objects"]}

    for label, record in (("reference", reference), ("reproduction", reproduction)):
        for key in ("commit", "artifact_sha256", "primary_metric", "metric_json_pointer"):
            value = record.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{label}.{key} must be non-empty")
        commit = record.get("commit")
        if isinstance(commit, str) and not re.fullmatch(r"[0-9a-f]{40}", commit):
            errors.append(f"{label}.commit must be a 40-character lowercase git SHA")
        digest = record.get("artifact_sha256")
        if isinstance(digest, str) and (len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)):
            errors.append(f"{label}.artifact_sha256 must be lowercase SHA-256")
        artifact_path = record.get("artifact_path")
        if not isinstance(artifact_path, str) or not artifact_path.strip():
            errors.append(f"{label}.artifact_path must be a non-empty relative path")
        elif report_dir is None:
            errors.append(f"{label}.artifact_path cannot be verified without a report directory")
        else:
            try:
                root = report_dir.resolve()
                target = (root / artifact_path).resolve()
            except (OSError, RuntimeError, TypeError, ValueError):
                errors.append(f"{label}.artifact_path could not be resolved")
            else:
                if Path(artifact_path).is_absolute() or (target != root and root not in target.parents):
                    errors.append(f"{label}.artifact_path escapes the report directory")
                elif not target.is_file():
                    errors.append(f"{label}.artifact_path does not exist")
                else:
                    resolved_artifact_paths[label] = target
                    if isinstance(digest, str) and len(digest) == 64:
                        try:
                            actual_digest = _sha256(target)
                        except OSError:
                            errors.append(f"{label}.artifact_path could not be read")
                        else:
                            if actual_digest != digest:
                                errors.append(f"{label}.artifact_sha256 does not match artifact bytes")
                    pointer = record.get("metric_json_pointer")
                    try:
                        artifact_document = json.loads(
                            target.read_text(encoding="utf-8"),
                            object_pairs_hook=_unique_json_object,
                        )
                        artifact_metric = _json_pointer_value(artifact_document, pointer)
                    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                        errors.append(f"{label}.metric_json_pointer could not be verified: {exc}")
                    else:
                        declared_metric = record.get("value")
                        if (
                            isinstance(artifact_metric, bool)
                            or not isinstance(artifact_metric, (int, float))
                            or not math.isfinite(artifact_metric)
                            or isinstance(declared_metric, bool)
                            or not isinstance(declared_metric, (int, float))
                            or not math.isfinite(declared_metric)
                            or not math.isclose(float(artifact_metric), float(declared_metric), rel_tol=1e-12, abs_tol=1e-12)
                        ):
                            errors.append(f"{label}.value does not match the metric selected from artifact JSON")
        metric = record.get("value")
        if isinstance(metric, bool) or not isinstance(metric, (int, float)) or not math.isfinite(metric):
            errors.append(f"{label}.value must be finite numeric")

    tolerance = report.get("relative_tolerance", 0.20)
    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not math.isfinite(tolerance) or not 0 < tolerance <= 0.20:
        errors.append("relative_tolerance must be in (0, 0.20]; the frozen maximum is 20%")

    if reference.get("commit") != reproduction.get("commit"):
        errors.append("reference and reproduction must use the same frozen source commit")
    if reference.get("primary_metric") != reproduction.get("primary_metric"):
        errors.append("reference and reproduction primary_metric must match")
    if reference.get("artifact_path") == reproduction.get("artifact_path") or (
        "reference" in resolved_artifact_paths
        and "reproduction" in resolved_artifact_paths
        and resolved_artifact_paths["reference"] == resolved_artifact_paths["reproduction"]
    ):
        errors.append("reference and reproduction must use distinct raw artifact files")

    reference_value = reference.get("value")
    reproduced_value = reproduction.get("value")
    relative_difference = None
    numerical_pass = False
    if (
        not isinstance(reference_value, bool)
        and isinstance(reference_value, (int, float))
        and math.isfinite(reference_value)
        and reference_value > 0
        and not isinstance(reproduced_value, bool)
        and isinstance(reproduced_value, (int, float))
        and math.isfinite(reproduced_value)
    ):
        relative_difference = abs(reproduced_value - reference_value) / abs(reference_value)
        numerical_pass = relative_difference <= tolerance
    else:
        errors.append("reference value must be finite and strictly positive and reproduction value finite")

    return {
        "valid": not errors,
        "errors": errors,
        "relative_difference": relative_difference,
        "relative_tolerance": tolerance,
        "numerical_pass": bool(not errors and numerical_pass),
        "independence_status": "declared_not_authenticated",
        "g7_pass": False,  # External independence requires human authentication; this tool cannot certify it.
        "warning": (
            "A numerical match is not G7 proof until a reviewer verifies the external group's "
            "independence, clean-clone execution, frozen protocol, and raw artifact provenance."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"valid": False, "errors": [str(exc)]}, indent=2))
        return 1
    if not isinstance(report, dict):
        print(json.dumps({"valid": False, "errors": ["report root must be an object"]}, indent=2))
        return 1
    result = compare_reports(report, args.report.resolve().parent)
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
