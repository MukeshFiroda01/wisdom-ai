"""Capture a machine-readable environment manifest for NRA reproduction runs."""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

import numpy as np


def _cpu_model() -> str | None:
    candidates = (Path("/proc/cpuinfo"), Path("/sys/devices/virtual/dmi/id/product_name"))
    for path in candidates:
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if path.name == "cpuinfo":
            for line in content.splitlines():
                if line.lower().startswith(("model name", "hardware")):
                    return line.split(":", 1)[-1].strip()
        elif content.strip():
            return content.strip()
    return platform.processor() or None


def _git_commit() -> str | None:
    env_sha = os.environ.get("GITHUB_SHA")
    if env_sha:
        return env_sha
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def build_manifest() -> dict:
    blas_output = io.StringIO()
    with contextlib.redirect_stdout(blas_output):
        np.show_config()

    try:
        import scipy
        scipy_version = scipy.__version__
    except ImportError:
        scipy_version = None

    return {
        "git_commit": _git_commit(),
        "python": {
            "version": sys.version,
            "implementation": platform.python_implementation(),
            "compiler": platform.python_compiler(),
        },
        "operating_system": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "platform": platform.platform(),
        },
        "hardware": {
            "cpu_model": _cpu_model(),
            "logical_cpu_count": os.cpu_count(),
        },
        "numerical_libraries": {
            "numpy": np.__version__,
            "scipy": scipy_version,
            "blas_lapack_configuration": blas_output.getvalue(),
        },
        "ci": {
            "github_actions": os.environ.get("GITHUB_ACTIONS"),
            "runner_os": os.environ.get("RUNNER_OS"),
            "runner_arch": os.environ.get("RUNNER_ARCH"),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(build_manifest(), indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
