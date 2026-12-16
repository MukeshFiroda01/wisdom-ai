"""Every cloud image/audio path needs consent: user photos are never sent or trained on silently."""
import ast
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
processor_mod = pytest.importorskip("backend.multimodal.processor")
gateway = pytest.importorskip("backend.privacy.gateway")


class FakeRouter:
    def __init__(self, reply=""):
        self.reply, self.calls = reply, []

    def generate_with_image(self, **kw):
        self.calls.append(kw)
        return self.reply


def _proc(reply):
    p = processor_mod.MultimodalProcessor.__new__(processor_mod.MultimodalProcessor)
    p.router = FakeRouter(reply)
    return p


def test_uploaded_image_is_sent_as_private():
    p = _proc("A cat on a sofa")
    r = p.process_image(b"jpegbytes", "image/jpeg", "what is this?")
    assert r.success and r.text == "A cat on a sofa"
    assert p.router.calls[0]["private"] is True


@pytest.mark.parametrize("reply", [
    "\U0001F512 Privacy policy (consent) blocked cloud vision for this private image.",
    "I'm unable to process images at the moment.",
    "\u26a0\ufe0f no provider",
    "\U0001F50C unreachable",
])
def test_blocked_or_failed_reply_is_an_error_not_a_description(reply):
    r = _proc(reply).process_image(b"jpegbytes")
    assert r.success is False and r.text == "" and r.error == reply


def test_audio_upload_needs_consent(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k-test")
    monkeypatch.setenv("CLOUD_INFERENCE_POLICY", "consent")
    monkeypatch.delenv("CLOUD_CONSENT_DEFAULT", raising=False)
    posts = []
    monkeypatch.setattr(processor_mod.requests, "post",
                        lambda url, **kw: posts.append(url) or SimpleNamespace(
                            raise_for_status=lambda: None, text="hello"))
    p = _proc("")
    token = gateway.set_cloud_consent(None)
    try:
        r = p.transcribe_audio(b"audio")
    finally:
        gateway.reset_cloud_consent(token)
    assert r.success is False and "Privacy policy" in r.error and posts == []
    token = gateway.set_cloud_consent(True)
    try:
        r = p.transcribe_audio(b"audio")
    finally:
        gateway.reset_cloud_consent(token)
    assert r.success is True and r.text == "hello" and len(posts) == 1


@pytest.mark.parametrize("rel", [
    "backend/multimodal/processor.py", "backend/orchestrator.py",
    "backend/image_generator.py", "backend/routers/images.py",
])
def test_every_generate_with_image_call_is_private(rel):
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "attr", "") == "generate_with_image"]
    assert calls, f"{rel}: expected at least one generate_with_image call"
    for c in calls:
        kw = {k.arg: k.value for k in c.keywords}
        assert isinstance(kw.get("private"), ast.Constant) and kw["private"].value is True, rel
