#!/usr/bin/env python3
"""Patch 02 - fix 8 failing tests.

1. tests must not load the developer's real .env (its keys flip auth/routing behaviour)
2. delete patch_01_startup_greeting.py (already applied; its text trips the direct-provider guard)

Run from repo root. Idempotent, anchor-based.
"""
import os
import py_compile
import sys
from pathlib import Path

ROOT = Path.cwd()
CONF = ROOT / "tests" / "conftest.py"
MARK = "_dotenv.load_dotenv = lambda"

BLOCK = [
    "import os  # noqa: F401",
    "",
    "# Tests must never depend on the developer's real .env: keys in it change auth/routing",
    "# behaviour and make 'no keys configured' tests fail. Must run before backend imports.",
    "try:",
    "    import dotenv as _dotenv",
    "    _dotenv.load_dotenv = lambda *a, **k: False",
    "except Exception:",
    "    pass",
    "",
]

if not CONF.exists():
    print("PATCH FAILED: run from repo root (tests/conftest.py not found)")
    sys.exit(1)

src = CONF.read_text(encoding="utf-8")
if MARK in src:
    print("conftest.py already patched - skipping")
else:
    L = src.split("\n")
    i = next((n for n, s in enumerate(L) if s.strip() == "import pytest"), None)
    if i is None:
        print("PATCH FAILED: anchor 'import pytest' not found in conftest.py")
        sys.exit(1)
    L[i:i] = BLOCK
    CONF.write_text("\n".join(L), encoding="utf-8")
    print("patched tests/conftest.py")

py_compile.compile(str(CONF), doraise=True)

old = ROOT / "patch_01_startup_greeting.py"
if old.exists():
    os.remove(old)
    print("removed patch_01_startup_greeting.py")

print("OK - now run: python -m pytest tests -q")
