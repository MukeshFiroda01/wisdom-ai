#!/usr/bin/env python3
"""Patch 10 - add a GitHub Actions workflow that runs your tests on every push / pull request.

Creates .github/workflows/tests.yml. Run from repo root. Idempotent.
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
if not (ROOT / "backend").is_dir() or not (ROOT / "tests").is_dir():
    print("PATCH FAILED: run from repo root (backend/ and tests/ not found)")
    sys.exit(1)

WORKFLOW = '''name: tests

on:
  push:
  pull_request:

concurrency:
  group: tests-${{ github.ref }}
  cancel-in-progress: true

jobs:
  pytest:
    runs-on: ubuntu-latest
    timeout-minutes: 25
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip

      # ChromaDB downloads a small embedding model on first use; cache it between runs.
      - uses: actions/cache@v4
        with:
          path: ~/.cache/chroma
          key: chroma-onnx-v1

      - name: Install dependencies
        run: pip install -r requirements.txt pytest

      - name: Python tests (no .env and no provider keys, so the suite must pass without secrets)
        run: python -m pytest tests -q

      - uses: actions/setup-node@v4
        with:
          node-version: "22"

      - name: Cloudflare gateway worker tests
        run: node deploy/cloudflare-gateway/test_worker.mjs
'''

try:
    import yaml
    data = yaml.safe_load(WORKFLOW)
    assert "pytest" in data["jobs"] and len(data["jobs"]["pytest"]["steps"]) >= 6
    print("workflow YAML is valid")
except ImportError:
    pass
except Exception as e:                      # never write a broken workflow
    print("PATCH FAILED: workflow YAML is invalid:", e)
    sys.exit(1)

target = ROOT / ".github" / "workflows" / "tests.yml"
if target.exists() and target.read_text(encoding="utf-8") == WORKFLOW:
    print("tests.yml already present - skipping")
else:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(WORKFLOW, encoding="utf-8")
    print("created .github/workflows/tests.yml")

print("OK - commit and push it. NOTE: pushing a workflow file needs the 'workflow' scope on your token.")
