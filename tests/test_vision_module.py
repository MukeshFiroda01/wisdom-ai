"""vision_module: camera frames and screen captures go through AIRouter as PRIVATE images."""
import base64
from pathlib import Path

import pytest

import vision_module as vm

router_mod = pytest.importorskip("backend.providers.router")
B64 = base64.b64encode(b"fake-jpeg-bytes").decode()


class FakeRouter:
    def __init__(self, reply="", boom=False):
        self.reply, self.boom, self.calls = reply, boom, []

    def generate_with_image(self, prompt, image_bytes, **kw):
        self.calls.append((prompt, image_bytes, kw))
        if self.boom:
            raise RuntimeError("down")
        return self.reply


@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    monkeypatch.setattr(vm, "_vision_blocked_until", 0.0)


def _use(monkeypatch, router):
    monkeypatch.setattr(router_mod, "get_router", lambda: router)


def test_camera_frame_is_private_and_labelled_camera(monkeypatch):
    fake = FakeRouter("Person typing")
    _use(monkeypatch, fake)
    monkeypatch.setattr(vm, "_frame_to_b64", lambda f: B64)
    assert vm.describe_camera_scene(object()) == "Person typing"
    _, img, kw = fake.calls[0]
    assert img == b"fake-jpeg-bytes" and kw["private"] is True and kw["domain"] == "camera"


def test_screen_is_private_and_labelled_screen(monkeypatch):
    fake = FakeRouter("VS Code open")
    _use(monkeypatch, fake)
    assert vm.describe_screen(B64) == "VS Code open"
    assert fake.calls[0][2]["private"] is True and fake.calls[0][2]["domain"] == "screen"


@pytest.mark.parametrize("reply", [
    "\U0001F512 Privacy policy (consent) blocked cloud vision for this private image.",
    "\u26a0\ufe0f something",
    "I'm unable to process images at the moment.",
    "",
])
def test_failure_text_is_never_returned_as_a_description(monkeypatch, reply):
    _use(monkeypatch, FakeRouter(reply))
    assert vm.describe_screen(B64) == ""


def test_exception_returns_empty(monkeypatch):
    _use(monkeypatch, FakeRouter(boom=True))
    assert vm.describe_screen(B64) == ""


def test_blocked_answer_pauses_the_background_loops(monkeypatch):
    fake = FakeRouter("\U0001F512 blocked")
    _use(monkeypatch, fake)
    vm.describe_screen(B64)
    vm.describe_screen(B64)
    assert len(fake.calls) == 1            # second call skipped during the cooldown
    monkeypatch.setattr(vm, "_vision_blocked_until", 0.0)
    vm.describe_screen(B64)
    assert len(fake.calls) == 2


def test_full_scene_analysis_when_blocked(monkeypatch):
    _use(monkeypatch, FakeRouter("\U0001F512 blocked"))
    monkeypatch.setattr(vm, "detect_objects", lambda f: [])
    monkeypatch.setattr(vm, "_frame_to_b64", lambda f: B64)
    assert vm.full_scene_analysis(object(), B64) == "Unable to analyse scene."


def test_module_has_no_direct_provider_host():
    assert ("api." + "groq.com") not in Path(vm.__file__).read_text(encoding="utf-8")
