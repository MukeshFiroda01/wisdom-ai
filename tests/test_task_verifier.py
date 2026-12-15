"""task_verifier: screenshots go through AIRouter as PRIVATE images; failures never leak out."""
import base64
from pathlib import Path
from types import SimpleNamespace

import pytest

import task_verifier as tv

router_mod = pytest.importorskip("backend.providers.router")
gateway = pytest.importorskip("backend.privacy.gateway")
B64 = base64.b64encode(b"fake-jpeg-bytes").decode()


class FakeRouter:
    def __init__(self, reply="", boom=False):
        self.reply, self.boom, self.calls = reply, boom, []

    def generate_with_image(self, prompt, image_bytes, **kw):
        self.calls.append((prompt, image_bytes, kw))
        if self.boom:
            raise RuntimeError("down")
        return self.reply


def _use(monkeypatch, router):
    monkeypatch.setattr(router_mod, "get_router", lambda: router)


def test_screenshot_is_sent_as_private_and_not_for_training(monkeypatch):
    fake = FakeRouter("It worked")
    _use(monkeypatch, fake)
    assert tv._ask_vision(B64, "did it work?") == "It worked"
    prompt, img, kw = fake.calls[0]
    assert img == b"fake-jpeg-bytes" and kw["private"] is True and kw["domain"] == "screen"


@pytest.mark.parametrize("reply", [
    "\U0001F512 Privacy policy (consent) blocked cloud vision for this private image.",
    "\u26a0\ufe0f something",
    "I'm unable to process images at the moment.",
    "",
])
def test_router_failure_text_is_not_treated_as_an_answer(monkeypatch, reply):
    _use(monkeypatch, FakeRouter(reply))
    assert tv._ask_vision(B64, "x") == ""


def test_router_exception_returns_empty(monkeypatch):
    _use(monkeypatch, FakeRouter(boom=True))
    assert tv._ask_vision(B64, "x") == ""


def test_verify_task_trusts_action_when_vision_blocked(monkeypatch):
    _use(monkeypatch, FakeRouter("\U0001F512 blocked"))
    monkeypatch.setattr(tv, "_capture_b64", lambda: B64)
    out = tv.verify_task("open notepad", B64, B64)
    assert out["success"] is True and out["verified"] is False


def test_module_has_no_direct_provider_host():
    assert ("api." + "groq.com") not in Path(tv.__file__).read_text(encoding="utf-8")


def _router_with_fake_vision(monkeypatch):
    r = router_mod.AIRouter()
    cand = SimpleNamespace(health_key=None, provider_name="fake", model_id="m")
    monkeypatch.setattr(r, "_select_candidates", lambda *a, **k: [cand])
    monkeypatch.setattr(r, "_call_vision", lambda *a, **k: SimpleNamespace(success=True, text="ok"))
    learned = []
    monkeypatch.setattr(r.teacher, "process", lambda **kw: learned.append(kw))
    return r, learned


def test_private_image_blocked_without_consent(monkeypatch):
    monkeypatch.setenv("CLOUD_INFERENCE_POLICY", "consent")
    monkeypatch.delenv("CLOUD_CONSENT_DEFAULT", raising=False)
    r, learned = _router_with_fake_vision(monkeypatch)
    token = gateway.set_cloud_consent(None)
    try:
        out = r.generate_with_image("p", b"img", private=True)
    finally:
        gateway.reset_cloud_consent(token)
    assert out.startswith("\U0001F512") and learned == []


def test_private_image_with_consent_is_never_training_data(monkeypatch):
    r, learned = _router_with_fake_vision(monkeypatch)
    token = gateway.set_cloud_consent(True)
    try:
        assert r.generate_with_image("p", b"img", private=True) == "ok"
        assert learned == []
        assert r.generate_with_image("p", b"img") == "ok"   # normal images still feed learning
        assert len(learned) == 1
    finally:
        gateway.reset_cloud_consent(token)
