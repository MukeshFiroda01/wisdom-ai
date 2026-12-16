"""command_learner: spoken commands go through AIRouter; failures never become 'answers'."""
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
