#!/usr/bin/env python3
"""Patch 11 - pin tokenizers<1.0 (fixes the red CI run, and a fresh Render/Docker install).

chromadb 1.5.x calls Tokenizer.enable_truncation(), which was removed in tokenizers 1.0.0.
chromadb only requires 'tokenizers>=0.13.2', so a fresh install picks 1.0.0 and memory
storage breaks. Your machine still has an older tokenizers, which is why it worked locally.

Run from repo root. Idempotent, anchor-based.
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
REQ = ROOT / "requirements.txt"
NEWTEST = ROOT / "tests" / "test_dependency_compat.py"

if not REQ.exists():
    print("PATCH FAILED: run from repo root (requirements.txt not found)")
    sys.exit(1)

lines = REQ.read_text(encoding="utf-8").split("\n")
if any(l.strip().lower().startswith("tokenizers") for l in lines):
    print("requirements.txt already pins tokenizers - skipping")
else:
    i = next((n for n, l in enumerate(lines) if l.strip().lower().startswith("chromadb")), None)
    if i is None:
        print("PATCH FAILED: anchor 'chromadb' not found in requirements.txt")
        sys.exit(1)
    lines[i + 1:i + 1] = [
        "tokenizers<1.0              # chromadb 1.5.x needs Tokenizer.enable_truncation (removed in 1.0.0)",
    ]
    REQ.write_text("\n".join(lines), encoding="utf-8")
    print("pinned tokenizers<1.0 in requirements.txt")

TEST = '''"""Dependency sanity: fresh installs must keep ChromaDB's embedding tokenizer working."""
import pytest


def test_tokenizers_has_enable_truncation():
    tokenizers = pytest.importorskip("tokenizers")
    assert hasattr(tokenizers.Tokenizer, "enable_truncation"), (
        f"tokenizers {tokenizers.__version__} is too new for chromadb 1.5.x; "
        "requirements.txt must pin tokenizers<1.0")
'''
if not NEWTEST.exists():
    NEWTEST.write_text(TEST, encoding="utf-8")
    print("created tests/test_dependency_compat.py")

print("OK - now run: python -m pytest tests -q")
