#!/usr/bin/env python3
"""Patch 05 - route vision_module.py (webcam + screen analysis) through AIRouter, privately.

Camera frames and screen captures are the most private data WISDOM touches:
  * cloud vision now needs explicit consent (router `private=True` from patch 04)
  * answers are never kept as training data
  * after a blocked/failed answer the background loops pause 60 s instead of retrying nonstop

Run from repo root AFTER patch 04. Idempotent, anchor-based.
"""
import py_compile
import re
import sys
from pathlib import Path

ROOT = Path.cwd()
VM = ROOT / "vision_module.py"
GUARD = ROOT / "tests" / "test_no_direct_provider_calls.py"
NEWTEST = ROOT / "tests" / "test_vision_module.py"
HOST = "api." + "groq.com"


def die(msg):
    print("PATCH FAILED:", msg)
    sys.exit(1)


def find(L, pred, start=0, what=""):
    for i in range(start, len(L)):
        if pred(L[i]):
            return i
    die("anchor not found: " + what)


if not VM.exists():
    die("run from repo root (vision_module.py not found)")

NEW_ASK = '''def _ask_vision(b64_image: str, prompt: str, max_tokens: int = 256, domain: str = "screen") -> str:
    """Ask a vision model about a camera frame / screen capture via AIRouter.

    These images are private: cloud vision needs explicit consent and answers are never kept
    as training data. After a blocked/failed answer we stop asking for a minute so the
    background camera/screen loops do not hammer the router.
    """
    global _vision_blocked_until
    if not b64_image or time.time() < _vision_blocked_until:
        return ""
    try:
        from backend.providers.router import get_router
        text = (get_router().generate_with_image(
            prompt, base64.b64decode(b64_image), mime_type="image/jpeg", task_type="vision",
            temperature=0.1, max_tokens=max_tokens, domain=domain, private=True) or "").strip()
    except Exception as e:
        logger.debug(f"Vision error: {e}")
        text = ""
    if not text or text.startswith(_VISION_FAIL):
        _vision_blocked_until = time.time() + _VISION_COOLDOWN
        return ""
    return text'''.split("\n")

src = VM.read_text(encoding="utf-8")
if "_VISION_FAIL" in src:
    print("vision_module.py already patched - skipping")
else:
    L = src.split("\n")

    # 1. drop the optional-httpx import block
    h = find(L, lambda s: s.strip() == "import httpx", 0, "import httpx")
    if L[h - 1].strip() != "try:" or "HTTPX_OK = False" not in L[h + 3]:
        die("httpx try-block has an unexpected shape")
    del L[h - 1:h + 4]

    # 2. replace the Groq constants
    for pat in ("_groq_key", "_GROQ_VISION_URL"):
        del L[find(L, lambda s, p=pat: s.startswith(p), 0, pat)]
    m = find(L, lambda s: s.startswith("_VISION_MODEL"), 0, "_VISION_MODEL")
    L[m:m + 1] = [
        '_VISION_FAIL     = ("\\U0001F512", "\\U0001F50C", "\\u26a0", "I\'m unable")',
        "_VISION_COOLDOWN = 60.0      # seconds to pause after a blocked/failed answer",
        "_vision_blocked_until = 0.0",
    ]

    # 3. replace _ask_vision
    a = find(L, lambda s: s.startswith("def _ask_vision("), 0, "def _ask_vision")
    b = find(L, lambda s: s.startswith("def ") or s.startswith("class "), a + 1, "end of _ask_vision")
    while b > a and not L[b - 1].strip():
        b -= 1
    L[a:b] = NEW_ASK

    # 4. label the camera calls
    for fn, tok in (("def describe_camera_scene(", "max_tokens=150,"), ("def full_scene_analysis(", "max_tokens=200,")):
        f = find(L, lambda s, x=fn: s.startswith(x), 0, fn)
        t = find(L, lambda s, x=tok: x in s, f, tok)
        indent = re.match(r"\s*", L[t]).group(0)
        L.insert(t + 1, indent + 'domain="camera",')

    new = "\n".join(L)
    if HOST in new or "httpx" in new or "_groq_key" in new or "HTTPX_OK" in new:
        die("leftover provider code in vision_module.py")
    VM.write_text(new, encoding="utf-8")
    print("patched vision_module.py")
py_compile.compile(str(VM), doraise=True)

if GUARD.exists():
    g = GUARD.read_text(encoding="utf-8")
    g2 = re.sub(r'[ \t]*"vision_module\.py",', "", g)          # same-line only: never eat a newline
    g2 = re.sub(r',[ \t]*"vision_module\.py"', "", g2)
    if g2 != g:
        GUARD.write_text(g2, encoding="utf-8")
        py_compile.compile(str(GUARD), doraise=True)
        import ast
        tree = ast.parse(g2)
        leaks = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
                     and getattr(n.targets[0], "id", "") == "KNOWN_LEAKS")
        kept = {e.value for e in leaks.elts}
        if "vision_module.py" in kept or not {"command_learner.py", "wisdom_agent.py"} <= kept:
            GUARD.write_text(g, encoding="utf-8")
            die("allowlist edit went wrong - guard test restored, nothing changed there")
        print("removed vision_module.py from KNOWN_LEAKS")

TEST = '''"""vision_module: camera frames and screen captures go through AIRouter as PRIVATE images."""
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
    "\\U0001F512 Privacy policy (consent) blocked cloud vision for this private image.",
    "\\u26a0\\ufe0f something",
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
    fake = FakeRouter("\\U0001F512 blocked")
    _use(monkeypatch, fake)
    vm.describe_screen(B64)
    vm.describe_screen(B64)
    assert len(fake.calls) == 1            # second call skipped during the cooldown
    monkeypatch.setattr(vm, "_vision_blocked_until", 0.0)
    vm.describe_screen(B64)
    assert len(fake.calls) == 2


def test_full_scene_analysis_when_blocked(monkeypatch):
    _use(monkeypatch, FakeRouter("\\U0001F512 blocked"))
    monkeypatch.setattr(vm, "detect_objects", lambda f: [])
    monkeypatch.setattr(vm, "_frame_to_b64", lambda f: B64)
    assert vm.full_scene_analysis(object(), B64) == "Unable to analyse scene."


def test_module_has_no_direct_provider_host():
    assert ("api." + "groq.com") not in Path(vm.__file__).read_text(encoding="utf-8")
'''
if not NEWTEST.exists():
    NEWTEST.write_text(TEST, encoding="utf-8")
    print("created tests/test_vision_module.py")

print("OK - now run: python -m pytest tests -q")
