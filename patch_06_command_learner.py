#!/usr/bin/env python3
"""Patch 06 - route command_learner.py (what you SAY to WISDOM) through AIRouter.

Your spoken commands used to go straight to Groq. Now they go through the router, so cloud
consent, redaction and self-hosted routing apply. When cloud isn't allowed the three helpers
return None, exactly like the old "no GROQ_API_KEY" path, so nothing crashes.

Run from repo root AFTER patch 05. Idempotent, anchor-based.
"""
import ast
import py_compile
import re
import sys
from pathlib import Path

ROOT = Path.cwd()
CL = ROOT / "command_learner.py"
GUARD = ROOT / "tests" / "test_no_direct_provider_calls.py"
NEWTEST = ROOT / "tests" / "test_command_learner.py"
HOST = "api." + "groq.com"


def die(msg):
    print("PATCH FAILED:", msg)
    sys.exit(1)


def find(L, pred, start=0, what=""):
    for i in range(start, len(L)):
        if pred(L[i]):
            return i
    die("anchor not found: " + what)


if not CL.exists():
    die("run from repo root (command_learner.py not found)")

HELPER = r'''_FAIL = ("\U0001F512", "\U0001F50C", "\u26a0", "All configured providers")


def _llm_json(system: str, user: str, max_tokens: int, temperature: float) -> Optional[dict]:
    """One JSON answer via AIRouter (consent, redaction, self-hosted routing apply).

    Returns None when the router is blocked/unavailable or the answer is not a JSON object.
    """
    try:
        from backend.providers.router import get_router
        text = get_router().generate(user, task_type="fast", system=system, temperature=temperature,
                                     max_tokens=max_tokens, domain="general", no_cache=True)
    except Exception as e:
        logger.debug(f"LLM error: {e}")
        return None
    text = (text or "").strip()
    if not text or text.startswith(_FAIL):
        return None
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return None
    return data if isinstance(data, dict) else None'''.split("\n")

BODIES = {
    "def _classify_command(": [
        "    return _llm_json(system, user_msg, max_tokens=200, temperature=0.1)",
    ],
    "def _reason_about_unknown(": [
        '    return _llm_json(system, f"Unknown command: {raw_text}", max_tokens=150, temperature=0.2)',
    ],
    "def _get_alternative_approach(": [
        "    data = _llm_json(",
        '        "",',
        "        (",
        "            f\"Command: '{raw_text}'\\n\"",
        '            f"Tried: {failed_action} \u2192 Error: {error_msg}\\n"',
        '            "Suggest a different action to achieve the same goal.\\n"',
        '            "Respond ONLY in JSON: "',
        "            '{\"action\": \"...\", \"params\": {}, \"reasoning\": \"...\"}'",
        "        ),",
        "        max_tokens=120, temperature=0.3,",
        "    )",
        '    if data and data.get("action") and data["action"] != failed_action:',
        "        return data",
        "    return None",
    ],
}

src = CL.read_text(encoding="utf-8")
if "_llm_json" in src:
    print("command_learner.py already patched - skipping")
else:
    L = src.split("\n")

    # 1. constants -> helper
    for pat in ("_GROQ_KEY", "_GROQ_URL"):
        del L[find(L, lambda s, p=pat: s.startswith(p), 0, pat)]
    m = find(L, lambda s: s.startswith("_MODEL"), 0, "_MODEL")
    L[m:m + 1] = HELPER

    # 2. the three functions
    for sig, body in BODIES.items():
        d = find(L, lambda s, x=sig: s.startswith(x), 0, sig)
        # function end = next top-level def / banner comment
        e = find(L, lambda s: s.startswith("def ") or s.startswith("# \u2500"), d + 1, "end of " + sig)
        # drop the old key guard
        g = find(L, lambda s: s.strip() == "if not _GROQ_KEY:", d, "key guard in " + sig)
        if g >= e:
            die("key guard outside " + sig)
        del L[g:g + 2]
        e -= 2
        t = find(L, lambda s: s == "    try:", d, "try: in " + sig)
        r = max(i for i in range(t, e) if L[i] == "    return None")
        L[t:r + 1] = body

    new = "\n".join(L)
    if HOST in new or "_GROQ" in new or "httpx" in new:
        die("leftover provider code in command_learner.py")
    CL.write_text(new, encoding="utf-8")
    print("patched command_learner.py")
py_compile.compile(str(CL), doraise=True)

if GUARD.exists():
    g = GUARD.read_text(encoding="utf-8")
    g2 = re.sub(r'[ \t]*"command_learner\.py",', "", g)
    g2 = re.sub(r',[ \t]*"command_learner\.py"', "", g2)
    if g2 != g:
        GUARD.write_text(g2, encoding="utf-8")
        py_compile.compile(str(GUARD), doraise=True)
        tree = ast.parse(g2)
        leaks = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
                     and getattr(n.targets[0], "id", "") == "KNOWN_LEAKS")
        kept = {e.value for e in leaks.elts}
        if "command_learner.py" in kept or "wisdom_agent.py" not in kept:
            GUARD.write_text(g, encoding="utf-8")
            die("allowlist edit went wrong - guard test restored, nothing changed there")
        print("removed command_learner.py from KNOWN_LEAKS")

TEST = r'''"""command_learner: spoken commands go through AIRouter; failures never become 'answers'."""
from pathlib import Path

import pytest

import command_learner as cl

router_mod = pytest.importorskip("backend.providers.router")


class FakeRouter:
    def __init__(self, reply="", boom=False):
        self.reply, self.boom, self.calls = reply, boom, []

    def generate(self, prompt, **kw):
        self.calls.append((prompt, kw))
        if self.boom:
            raise RuntimeError("down")
        return self.reply


def _use(monkeypatch, router):
    monkeypatch.setattr(router_mod, "get_router", lambda: router)


def test_classify_returns_parsed_json_and_passes_system_prompt(monkeypatch):
    fake = FakeRouter('{"action": "set_volume", "params": {"delta": 10}, "is_unknown": false}')
    _use(monkeypatch, fake)
    out = cl._classify_command("awaaz badhao")
    assert out["action"] == "set_volume"
    prompt, kw = fake.calls[0]
    assert "awaaz badhao" in prompt and "command classifier" in kw["system"]


def test_json_inside_markdown_fences_is_accepted(monkeypatch):
    _use(monkeypatch, FakeRouter('```json\n{"best_action": "open_app", "confidence": 0.8}\n```'))
    assert cl._reason_about_unknown("kholo chrome")["best_action"] == "open_app"


@pytest.mark.parametrize("reply", [
    "\U0001F512 Privacy policy (consent) blocked cloud models for this request",
    "\U0001F50C Self-hosted model is configured but unreachable.",
    "\u26a0\ufe0f No AI provider API keys or active compute nodes are configured.",
    "All configured providers are currently rate-limited.",
    "not json at all",
    '["a", "list"]',
    "",
])
def test_blocked_or_garbage_returns_none(monkeypatch, reply):
    _use(monkeypatch, FakeRouter(reply))
    assert cl._classify_command("x") is None
    assert cl._reason_about_unknown("x") is None
    assert cl._get_alternative_approach("x", "open_app", "err") is None


def test_router_exception_returns_none(monkeypatch):
    _use(monkeypatch, FakeRouter(boom=True))
    assert cl._classify_command("x") is None


def test_alternative_must_differ_from_failed_action(monkeypatch):
    _use(monkeypatch, FakeRouter('{"action": "open_app", "params": {}}'))
    assert cl._get_alternative_approach("x", "open_app", "err") is None
    _use(monkeypatch, FakeRouter('{"action": "open_url", "params": {}}'))
    assert cl._get_alternative_approach("x", "open_app", "err")["action"] == "open_url"


def test_module_has_no_direct_provider_host():
    assert ("api." + "groq.com") not in Path(cl.__file__).read_text(encoding="utf-8")
'''
if not NEWTEST.exists():
    NEWTEST.write_text(TEST, encoding="utf-8")
    print("created tests/test_command_learner.py")

print("OK - now run: python -m pytest tests -q")
