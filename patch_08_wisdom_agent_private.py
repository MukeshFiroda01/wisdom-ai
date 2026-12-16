#!/usr/bin/env python3
"""Patch 08 - wisdom_agent.py, part 2: the two PRIVATE cloud calls.

1. vision_act_loop (screenshots every step) -> AIRouter vision, private=True:
   needs cloud consent, never training data; if blocked the loop stops with a clear error
   instead of retrying every step.
2. _orb_transcribe (your VOICE sent to cloud Whisper) -> now needs cloud consent too.
   Audio can't be redacted, so no consent = no upload. Fails CLOSED.
   (Keep cloud voice on by setting CLOUD_CONSENT_DEFAULT=true in .env, or wait for local STT.)

Run from repo root AFTER patch 07. Idempotent, anchor-based.
"""
import py_compile
import sys
from pathlib import Path

ROOT = Path.cwd()
WA = ROOT / "wisdom_agent.py"
NEWTEST = ROOT / "tests" / "test_wisdom_agent_private.py"
CHAT_URL = "https://api." + "groq.com/openai/v1/chat/completions"


def die(msg):
    print("PATCH FAILED:", msg)
    sys.exit(1)


def find(L, pred, start=0, what=""):
    for i in range(start, len(L)):
        if pred(L[i]):
            return i
    die("anchor not found: " + what)


if not WA.exists():
    die("run from repo root (wisdom_agent.py not found)")

HELPER = r'''class _VisionBlocked(RuntimeError):
    """Cloud vision refused by the privacy policy (distinct from an ordinary API failure)."""


def _router_vision(b64: str, prompt: str, max_tokens: int = 320) -> str:
    """Ask a vision model about a screenshot via AIRouter.

    Screens are private: cloud vision needs explicit consent and the answer is never kept as
    training data. Raises _VisionBlocked when the privacy policy blocks it.
    """
    import base64 as _b64
    from backend.providers.router import get_router
    text = (get_router().generate_with_image(
        prompt, _b64.b64decode(b64), mime_type="image/jpeg", task_type="vision",
        temperature=0.05, max_tokens=max_tokens, domain="screen", private=True) or "").strip()
    if text.startswith("\U0001F512"):
        raise _VisionBlocked(text)
    if not text or text.startswith(_ROUTER_FAIL) or text.startswith("I'm unable"):
        raise RuntimeError("vision model unavailable")
    return text


if "logger" not in globals():     # wisdom_agent.py logged through `logger` but never defined it
    import logging as _logging
    logger = _logging.getLogger("wisdom_agent")'''.split("\n")

VISION_BLOCK = [
    "        # 2. Ask a vision model via AIRouter (screens are private: consent required)",
    "        try:",
    "            raw_text = _router_vision(b64, VISION_PROMPT, max_tokens=320)",
    "        except _VisionBlocked as e:",
    '            steps_log.append({"step": step_num+1, "error": str(e)})',
    '            return {"success": False, "error": str(e), "steps": steps_log}',
]

src = WA.read_text(encoding="utf-8")
if "_router_vision" in src:
    print("wisdom_agent.py already patched - skipping")
else:
    if "_router_post" not in src:
        die("apply patch 07 first")
    L = src.split("\n")

    # (a) helper after the _router_post bridge
    r = find(L, lambda s: s.strip() == "return _RouterResp(text)", 0, "end of _router_post")
    L[r + 1:r + 1] = [""] + [""] + HELPER

    # (b) vision loop: replace the urllib/Groq request with the private router call
    s = find(L, lambda s: s.strip() == "# 2. Call Groq vision", 0, "'# 2. Call Groq vision'")
    e = find(L, lambda x: x.strip().startswith('raw_text = raw_json["choices"][0]["message"]["content"]'),
             s, "raw_text assignment")
    if L[e + 1].strip() != "except Exception as e:":
        die("unexpected shape after the vision request")
    L[s:e + 1] = VISION_BLOCK

    # (c) loop guard: key check -> router availability
    g = find(L, lambda x: 'GROQ_API_KEY not set", "steps": []' in x, 0, "vision loop key guard")
    if L[g - 1].strip() != "if not groq_key:" or L[g - 2].strip() != 'groq_key = os.getenv("GROQ_API_KEY", "")':
        die("unexpected shape of the vision loop key guard")
    L[g] = L[g].replace("GROQ_API_KEY not set", "AI model router unavailable")
    L[g - 1] = L[g - 1].replace("not groq_key", "not _llm_ready()")
    del L[g - 2]

    # (d) voice: consent gate (fail closed) before the audio upload
    t = find(L, lambda x: x.strip().startswith("def _orb_transcribe("), 0, "def _orb_transcribe")
    k = find(L, lambda x: x.strip() == 'if not groq_key: return ""', t, "key check in _orb_transcribe")
    ind = L[k][:len(L[k]) - len(L[k].lstrip())]
    GATE = [
        "try:",
        "    from backend.privacy.gateway import external_allowed, note_external_blocked",
        "    _voice_ok = external_allowed()",
        "except Exception:",
        "    _voice_ok = False            # fail closed: never upload audio if the gateway is missing",
        "if not _voice_ok:",
        "    try:",
        "        note_external_blocked()",
        "    except Exception:",
        "        pass",
        '    if not getattr(_orb_transcribe, "_warned", False):',
        "        _orb_transcribe._warned = True",
        '        logger.warning("Voice transcription skipped: cloud speech-to-text needs consent "',
        '                       "(set CLOUD_CONSENT_DEFAULT=true in .env to allow it, or use local STT)")',
        '    return ""',
    ]
    L[k + 1:k + 1] = [ind + x for x in GATE]

    text = "\n".join(L)
    if CHAT_URL in text or "urlopen" in text.split("def vision_act_loop", 1)[-1].split("\ndef ", 1)[0]:
        die("direct vision call still present in vision_act_loop")
    WA.write_text(text, encoding="utf-8")
    print("patched wisdom_agent.py (vision loop + voice consent gate)")
py_compile.compile(str(WA), doraise=True)

TEST = r'''"""wisdom_agent private calls: screenshots via private AIRouter vision; voice upload needs consent."""
import ast
import base64
import os
import sys
import types
from pathlib import Path

import pytest

router_mod = pytest.importorskip("backend.providers.router")
gateway = pytest.importorskip("backend.privacy.gateway")
SRC = (Path(__file__).resolve().parents[1] / "wisdom_agent.py").read_text(encoding="utf-8")
TREE = ast.parse(SRC)
B64 = base64.b64encode(b"fake-jpeg").decode()


def _extract(names):
    nodes = []
    for n in TREE.body:
        got = {t.id for t in getattr(n, "targets", []) if hasattr(t, "id")} | {getattr(n, "name", "")}
        if got & names:
            nodes.append(n)
    space = {}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "wisdom_agent_private", "exec"), space)
    return space


@pytest.fixture(scope="module")
def ns():
    return _extract({"_ROUTER_FAIL", "_VisionBlocked", "_router_vision"})


class FakeRouter:
    def __init__(self, reply=""):
        self.reply, self.calls = reply, []

    def generate_with_image(self, prompt, image_bytes, **kw):
        self.calls.append((prompt, image_bytes, kw))
        return self.reply


def test_screenshot_goes_out_private(ns, monkeypatch):
    fake = FakeRouter('{"action": "wait"}')
    monkeypatch.setattr(router_mod, "get_router", lambda: fake)
    assert ns["_router_vision"](B64, "p") == '{"action": "wait"}'
    _, img, kw = fake.calls[0]
    assert img == b"fake-jpeg" and kw["private"] is True and kw["domain"] == "screen"


def test_privacy_block_is_distinguishable(ns, monkeypatch):
    monkeypatch.setattr(router_mod, "get_router", lambda: FakeRouter("\U0001F512 Privacy policy blocked"))
    with pytest.raises(ns["_VisionBlocked"]):
        ns["_router_vision"](B64, "p")


@pytest.mark.parametrize("reply", ["", "\u26a0\ufe0f no provider", "I'm unable to process images", "\U0001F50C down"])
def test_other_failures_are_plain_errors(ns, monkeypatch, reply):
    monkeypatch.setattr(router_mod, "get_router", lambda: FakeRouter(reply))
    with pytest.raises(RuntimeError) as ei:
        ns["_router_vision"](B64, "p")
    assert not isinstance(ei.value, ns["_VisionBlocked"]) or reply.startswith("\U0001F512")


def test_logger_is_defined_at_module_level():
    assert "logger = _logging.getLogger(" in SRC


def test_vision_loop_has_no_direct_request():
    loop = next(n for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef) and n.name == "vision_act_loop")
    seg = ast.get_source_segment(SRC, loop)
    assert "urlopen" not in seg and "chat/completions" not in seg and "_router_vision(" in seg


# ---- voice: _orb_transcribe must not upload audio without consent ------------------------
class _Log:
    def warning(self, *a, **k): pass
    def info(self, *a, **k): pass
    def debug(self, *a, **k): pass


def _transcribe_fn(monkeypatch, posts):
    fn = next(n for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef) and n.name == "_orb_transcribe")
    space = {"os": os, "logger": _Log()}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "orb_transcribe", "exec"), space)
    fake = types.ModuleType("httpx")

    def post(url, **kw):
        posts.append(url)
        return types.SimpleNamespace(status_code=200, json=lambda: {"text": "hey wisdom open chrome"})

    fake.post = post
    monkeypatch.setitem(sys.modules, "httpx", fake)
    monkeypatch.setenv("GROQ_API_KEY", "k-test")
    return space["_orb_transcribe"]


def test_voice_is_not_uploaded_without_consent(monkeypatch):
    monkeypatch.setenv("CLOUD_INFERENCE_POLICY", "consent")
    monkeypatch.delenv("CLOUD_CONSENT_DEFAULT", raising=False)
    posts = []
    fn = _transcribe_fn(monkeypatch, posts)
    token = gateway.set_cloud_consent(None)
    try:
        assert fn(b"audio") == ""
    finally:
        gateway.reset_cloud_consent(token)
    assert posts == []


def test_voice_is_transcribed_with_consent(monkeypatch):
    posts = []
    fn = _transcribe_fn(monkeypatch, posts)
    token = gateway.set_cloud_consent(True)
    try:
        assert fn(b"audio") == "open chrome"
    finally:
        gateway.reset_cloud_consent(token)
    assert len(posts) == 1
'''
if not NEWTEST.exists():
    NEWTEST.write_text(TEST, encoding="utf-8")
    print("created tests/test_wisdom_agent_private.py")

print("OK - now run: python -m pytest tests -q")
