"""wisdom_agent text-LLM bridge: AIRouter, never a provider. (Agent module is not imported:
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
