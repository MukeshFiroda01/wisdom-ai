#!/usr/bin/env python3
"""Patch 07 - wisdom_agent.py, part 1: all 15 text-LLM calls go through AIRouter.

Covers: _llm_fix, quality checks, deploy fixes, debug_and_fix, humanize, audit_project,
run_until_success (every `chat/completions` POST in laptop_action).
Part 2 (patch 08) handles the two PRIVATE ones: screenshots (vision_act_loop) and voice audio.

Approach: a small drop-in `_router_post(...)` returns a response-like object, so the 15 call
sites keep their existing parsing code. Blocked/unavailable -> raise_for_status() raises, which
the existing `except` handlers already treat as "LLM failed".

Run from repo root AFTER patch 06. Idempotent, anchor-based (counts asserted).
"""
import py_compile
import sys
from pathlib import Path

ROOT = Path.cwd()
WA = ROOT / "wisdom_agent.py"
NEWTEST = ROOT / "tests" / "test_wisdom_agent_router.py"
URL = "https://api." + "groq.com/openai/v1/chat/completions"


def die(msg):
    print("PATCH FAILED:", msg)
    sys.exit(1)


if not WA.exists():
    die("run from repo root (wisdom_agent.py not found)")

SHIM = r'''# --- AIRouter bridge (privacy gateway): replaces direct cloud chat calls -------------------
class _RouterResp:
    """Minimal stand-in for an HTTP response so existing call sites keep working unchanged."""

    def __init__(self, text: str):
        self.text = text
        self.status_code = 200 if text else 503

    def raise_for_status(self):
        if not self.text:
            raise RuntimeError("AI model unavailable (blocked by privacy policy or no provider)")

    def json(self):
        return {"choices": [{"message": {"content": self.text}}]}


_ROUTER_FAIL = ("\U0001F512", "\U0001F50C", "\u26a0", "All configured providers")


def _llm_ready() -> bool:
    try:
        from backend.providers.router import get_router  # noqa: F401
        return True
    except Exception:
        return False


def _router_post(json=None, timeout=None, **_ignored):
    """Drop-in for the old direct chat-completions POST: same payload, routed via AIRouter
    (cloud consent, redaction and self-hosted routing apply). Headers/model are ignored."""
    payload = json or {}
    messages = payload.get("messages") or []
    system = "\n".join(m["content"] for m in messages
                       if m.get("role") == "system" and isinstance(m.get("content"), str))
    turns = [m for m in messages if m.get("role") != "system" and isinstance(m.get("content"), str)]
    if len(turns) == 1:
        prompt = turns[0]["content"]
    else:
        prompt = "\n\n".join(f"{m.get('role', 'user')}: {m['content']}" for m in turns)
    max_tokens = int(payload.get("max_tokens") or 512)
    try:
        from backend.providers.router import get_router
        text = get_router().generate(
            prompt, task_type="coding" if max_tokens >= 2000 else "fast",
            temperature=float(payload.get("temperature", 0.3)), max_tokens=max_tokens,
            system=system, domain="code", no_cache=True)
    except Exception:
        text = ""
    text = (text or "").strip()
    if text.startswith(_ROUTER_FAIL):
        text = ""
    return _RouterResp(text)


'''.split("\n")

src = WA.read_text(encoding="utf-8")
if "_router_post" in src:
    print("wisdom_agent.py already patched - skipping")
else:
    L = src.split("\n")

    # 1. shim before the first top-level def/class
    first = next((i for i, s in enumerate(L) if s.startswith("def ") or s.startswith("class ")), None)
    if first is None:
        die("anchor not found: first top-level def")
    L[first:first] = SHIM

    # 2. call heads:  X = _hx.post(\n    "<chat url>",   ->   X = _router_post(
    n_sites = 0
    for i in range(len(L) - 1, 0, -1):
        if L[i].strip() == f'"{URL}",' and L[i - 1].rstrip().endswith("_hx.post("):
            L[i - 1] = L[i - 1].replace("_hx.post(", "_router_post(")
            del L[i]
            n_sites += 1
    if n_sites != 15:
        die(f"expected 15 chat-completions call sites, found {n_sites}")

    # 3. key guards -> router availability (single-line edits, next-line checked)
    n_guard = 0
    for i, s in enumerate(L[:-1]):
        nxt = L[i + 1].strip()
        if s.strip() == "if not groq_key:" and (nxt == "return {}" or nxt.startswith("return ActionResult(")):
            L[i] = s.replace("not groq_key", "not _llm_ready()")
            n_guard += 1
    if n_guard != 3:
        die(f"expected 3 simple key guards, found {n_guard}")

    text = "\n".join(L)
    swaps = [
        ("check_quality and groq_key:", "check_quality and _llm_ready():", 2),
        ("if not groq_key or not file_path:", "if not _llm_ready() or not file_path:", 1),
        ("No GROQ_API_KEY or file_path \u2014 cannot auto-fix",
         "No AI model available or no file_path \u2014 cannot auto-fix", 1),
        ("not smart_retry or not groq_key or attempt", "not smart_retry or not _llm_ready() or attempt", 1),
        ("GROQ_API_KEY required for humanize action",
         "No AI model available for humanize (blocked by privacy policy or router unavailable)", 1),
        ("GROQ_API_KEY required for audit_project",
         "No AI model available for audit_project (blocked by privacy policy or router unavailable)", 1),
    ]
    for old, new, cnt in swaps:
        if text.count(old) != cnt:
            die(f"expected {cnt}x {old!r}, found {text.count(old)}")
        text = text.replace(old, new)

    if text.count(URL) != 1:   # exactly one left on purpose: the screenshot loop (patch 08)
        die(f"expected 1 remaining chat-completions URL (vision_act_loop), found {text.count(URL)}")
    WA.write_text(text, encoding="utf-8")
    print(f"patched wisdom_agent.py ({n_sites} calls, {n_guard + 6} guards/messages)")
py_compile.compile(str(WA), doraise=True)

TEST = r'''"""wisdom_agent text-LLM bridge: AIRouter, never a provider. (Agent module is not imported:
it needs Windows/GUI libs, so the bridge is extracted from the source and tested in isolation.)"""
import ast
from pathlib import Path

import pytest

router_mod = pytest.importorskip("backend.providers.router")
SRC = (Path(__file__).resolve().parents[1] / "wisdom_agent.py").read_text(encoding="utf-8")
WANT = {"_RouterResp", "_ROUTER_FAIL", "_llm_ready", "_router_post"}


@pytest.fixture(scope="module")
def ns():
    tree = ast.parse(SRC)
    nodes = []
    for n in tree.body:
        names = {t.id for t in getattr(n, "targets", []) if hasattr(t, "id")} | {getattr(n, "name", "")}
        if names & WANT:
            nodes.append(n)
    mod = ast.Module(body=nodes, type_ignores=[])
    space = {}
    exec(compile(mod, "wisdom_agent_bridge", "exec"), space)
    return space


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


def test_payload_is_translated_and_response_looks_like_the_old_api(ns, monkeypatch):
    fake = FakeRouter("  fixed code  ")
    _use(monkeypatch, fake)
    r = ns["_router_post"](json={"model": "x", "messages": [{"role": "user", "content": "fix this"}],
                                 "max_tokens": 4096, "temperature": 0.1},
                           headers={"Authorization": "Bearer SECRET"}, timeout=40)
    r.raise_for_status()
    assert r.json()["choices"][0]["message"]["content"] == "fixed code"
    prompt, kw = fake.calls[0]
    assert prompt == "fix this" and kw["task_type"] == "coding" and kw["max_tokens"] == 4096
    assert "SECRET" not in str(fake.calls)           # headers are never forwarded


def test_system_and_multi_turn_messages(ns, monkeypatch):
    fake = FakeRouter("ok")
    _use(monkeypatch, fake)
    ns["_router_post"](json={"messages": [{"role": "system", "content": "be brief"},
                                          {"role": "user", "content": "a"},
                                          {"role": "assistant", "content": "b"}], "max_tokens": 100})
    prompt, kw = fake.calls[0]
    assert kw["system"] == "be brief" and kw["task_type"] == "fast"
    assert "user: a" in prompt and "assistant: b" in prompt


@pytest.mark.parametrize("reply", [
    "\U0001F512 Privacy policy (consent) blocked cloud models for this request",
    "\U0001F50C Self-hosted model is configured but unreachable.",
    "\u26a0\ufe0f No AI provider API keys or active compute nodes are configured.",
    "All configured providers are currently rate-limited.",
    "",
])
def test_blocked_or_failed_raises_like_an_http_error(ns, monkeypatch, reply):
    _use(monkeypatch, FakeRouter(reply))
    r = ns["_router_post"](json={"messages": [{"role": "user", "content": "x"}]})
    with pytest.raises(RuntimeError):
        r.raise_for_status()


def test_router_exception_raises_like_an_http_error(ns, monkeypatch):
    _use(monkeypatch, FakeRouter(boom=True))
    with pytest.raises(RuntimeError):
        ns["_router_post"](json={"messages": [{"role": "user", "content": "x"}]}).raise_for_status()


def test_all_text_calls_use_the_bridge():
    assert SRC.count("_router_post(") >= 15
'''
if not NEWTEST.exists():
    NEWTEST.write_text(TEST, encoding="utf-8")
    print("created tests/test_wisdom_agent_router.py")

print("OK - now run: python -m pytest tests -q")
