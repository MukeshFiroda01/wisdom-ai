#!/usr/bin/env python3
"""Patch 12 - a test that fails (locally AND in GitHub CI) if a real-looking API key or token
is committed, or if .env.example holds a non-placeholder value for a KEY/TOKEN/SECRET variable.

Why: 9 real keys ended up in old versions of .env.example on a public repo.
Run from repo root. Idempotent.
"""
import sys
from pathlib import Path

ROOT = Path.cwd()
NEWTEST = ROOT / "tests" / "test_no_secrets_committed.py"
if not (ROOT / "tests").is_dir():
    print("PATCH FAILED: run from repo root (tests/ not found)")
    sys.exit(1)

TEST = r'''"""No real secrets in the repo. Runs locally and in CI on every push."""
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PATTERNS = {
    "Groq key": r"gsk_[A-Za-z0-9]{20,}",
    "OpenRouter key": r"sk-or-v1-[A-Za-z0-9]{20,}",
    "Google API key": r"AIza[0-9A-Za-z_\-]{30,}",
    "Hugging Face token": r"hf_[A-Za-z0-9]{30,}",
    "GitHub token": r"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})",
    "OpenAI-style key": r"sk-[A-Za-z0-9]{32,}",
    "Private key block": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", "site-packages"}
SKIP_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".db", ".pyc", ".bin",
            ".safetensors", ".gguf", ".woff", ".woff2", ".mp3", ".mp4"}
# fake keys used on purpose by tests (and the one-time bundle that embeds a test)
SKIP_PATHS = {"wisdom_patch_bundle.py"}
SKIP_PREFIXES = ("tests/",)
WORDS = r"(?:[a-z]+|\d{1,3})(?:[_-](?:[a-z]+|\d{1,3}))*"   # words/short numbers: change_me_32_chars, dev_key_1
PLACEHOLDER = re.compile(
    r"^(|(?i:your[-_ a-z0-9]*|x+|\.\.\.|changeme|<.*>|replace.*|none|true|false|[0-9]+|https?://\S*)"
    rf"|{WORDS}(?:,{WORDS})*)$")
SECRET_VAR = re.compile(r"^([A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*)\s*=\s*(.*)$")


def _files():
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, timeout=30)
        names = [n for n in out.stdout.splitlines() if n] if out.returncode == 0 else []
    except Exception:
        names = []
    if not names:
        names = []
        for dp, dns, fns in os.walk(ROOT):
            dns[:] = [d for d in dns if d not in SKIP_DIRS]
            names += [str((Path(dp) / f).relative_to(ROOT).as_posix()) for f in fns]
    for n in names:
        p = ROOT / n
        base = Path(n).name
        if base.startswith(".env") and base != ".env.example":     # local, untracked secrets files
            continue
        if (p.suffix.lower() in SKIP_EXT or n in SKIP_PATHS or n.startswith(SKIP_PREFIXES)
                or any(part in SKIP_DIRS for part in p.parts) or not p.is_file()):
            continue
        try:
            if p.stat().st_size > 2_000_000:
                continue
        except OSError:
            continue
        yield n, p


def test_no_real_looking_secrets_in_tracked_files():
    hits = []
    for name, p in _files():
        text = p.read_text(encoding="utf-8", errors="ignore")
        for label, rx in PATTERNS.items():
            if re.search(rx, text):
                hits.append(f"{name}: {label}")   # never print the value itself
    assert not hits, "Possible real secrets committed (rotate them!): " + "; ".join(hits)


def test_env_example_only_has_placeholders():
    path = ROOT / ".env.example"
    if not path.exists():
        return
    bad = []
    for n, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
        m = SECRET_VAR.match(line.strip())
        if m and not PLACEHOLDER.match(m.group(2).split("#")[0].strip().strip("\"'")):
            bad.append(f"line {n} ({m.group(1)})")
    assert not bad, ".env.example must contain placeholders only: " + ", ".join(bad)
'''
if NEWTEST.exists():
    print("tests/test_no_secrets_committed.py already present - skipping")
else:
    NEWTEST.write_text(TEST, encoding="utf-8")
    print("created tests/test_no_secrets_committed.py")
print("OK - now run: python -m pytest tests -q")
