#!/usr/bin/env python3
"""Patch 03 - the direct-provider guard must not scan installed libraries (.venv etc).

Run from repo root. Idempotent, anchor-based.
"""
import py_compile
import sys
from pathlib import Path

T = Path.cwd() / "tests" / "test_no_direct_provider_calls.py"
MARK = "site-packages"
SKIP = [
    '        if any(part in {".venv", "venv", "site-packages", "node_modules", ".git"}',
    '               for part in rel.split("/")):',
    "            continue",
]

if not T.exists():
    print("PATCH FAILED: run from repo root (guard test not found)")
    sys.exit(1)

src = T.read_text(encoding="utf-8")
if MARK in src:
    print("guard test already patched - skipping")
else:
    L = src.split("\n")
    i = next((n for n, s in enumerate(L) if "rel = p.relative_to(ROOT).as_posix()" in s), None)
    if i is None:
        print("PATCH FAILED: anchor 'rel = p.relative_to(ROOT)' not found")
        sys.exit(1)
    L[i + 1:i + 1] = SKIP
    T.write_text("\n".join(L), encoding="utf-8")
    print("patched tests/test_no_direct_provider_calls.py")

py_compile.compile(str(T), doraise=True)
print("OK - now run: python -m pytest tests -q")
