"""wisdom_agent private calls: screenshots via private AIRouter vision; voice upload needs consent."""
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
