#!/usr/bin/env python3
"""Patch 09 - every place that sends YOUR images or audio to a cloud model now needs consent.

  * backend/multimodal/processor.py : process_image -> private image (consent, never training
    data; a blocked/failed reply is an ERROR, not a "description"); transcribe_audio -> consent gate
  * backend/orchestrator.py, backend/image_generator.py, backend/routers/images.py :
    their generate_with_image calls get private=True
  * router block message reworded so it tells you how to allow cloud (web pill / desktop .env)

The web app already has the "Local only / Cloud models: ON" pill (default OFF) that sends the
consent header, so this matches how the rest of the product works.

Run from repo root AFTER patch 08. Idempotent, anchor-based (paren counting).
"""
import py_compile
import sys
from pathlib import Path

ROOT = Path.cwd()
ROUTER = ROOT / "backend" / "providers" / "router.py"
PROC = ROOT / "backend" / "multimodal" / "processor.py"
ORCH = ROOT / "backend" / "orchestrator.py"
IMGEN = ROOT / "backend" / "image_generator.py"
IMGR = ROOT / "backend" / "routers" / "images.py"
NEWTEST = ROOT / "tests" / "test_image_callers_private.py"


def die(msg):
    print("PATCH FAILED:", msg)
    sys.exit(1)


def find(L, pred, start=0, what=""):
    for i in range(start, len(L)):
        if pred(L[i]):
            return i
    die("anchor not found: " + what)


def indent_of(s):
    return s[:len(s) - len(s.lstrip())]


def edit(path, fn, marker, label):
    if not path.exists():
        die(f"{path} not found - run from repo root")
    src = path.read_text(encoding="utf-8")
    if marker in src:
        print(f"{label}: already patched - skipping")
        return
    L = src.split("\n")
    fn(L)
    path.write_text("\n".join(L), encoding="utf-8")
    py_compile.compile(str(path), doraise=True)
    print(f"patched {label}")


# ------------------------------------------------------------------ router message
def router_msg(L):
    i = find(L, lambda s: "Screenshots are never sent to cloud models without consent." in s,
             0, "vision block message")
    ind = indent_of(L[i])
    L[i:i + 1] = [
        ind + '"private image. Allow cloud models first (web app: click the \'Local only\' pill; "',
        ind + '"desktop agent: set CLOUD_CONSENT_DEFAULT=true in .env), or use a local vision model.")',
    ]


edit(ROUTER, router_msg, "click the 'Local only' pill", "router.py (block message)")


# ------------------------------------------------------------------ processor
def processor(L):
    # module-level failure markers after `logger = ...`
    lg = find(L, lambda s: s.startswith("logger = "), 0, "module logger")
    L.insert(lg + 1, '_VISION_FAIL = ("\\U0001F512", "\\U0001F50C", "\\u26a0", "I\'m unable")  # blocked/failed replies')

    # process_image: private=True + failure handling
    d = find(L, lambda s: s.strip().startswith("def process_image("), 0, "def process_image")
    c = find(L, lambda s: "description = self.router.generate_with_image(" in s, d, "generate_with_image call")
    tt = find(L, lambda s: s.strip().startswith('task_type   = "vision"'), c, "task_type line")
    L.insert(tt + 1, indent_of(L[tt]) + "private     = True,        # user images: consent required, never training data")
    depth, e = 0, c
    while True:
        depth += L[e].count("(") - L[e].count(")")
        if depth <= 0:
            break
        e += 1
    ind = indent_of(L[c])
    L[e + 1:e + 1] = [
        ind + 'if (description or "").startswith(_VISION_FAIL):   # blocked / unavailable is an error, not a description',
        ind + "    return ProcessedContent(",
        ind + '        content_type=ContentType.IMAGE, text="", original="image",',
        ind + "        success=False, error=description)",
    ]

    # transcribe_audio: consent gate (fail closed: an import error raises -> caught by caller path)
    t = find(L, lambda s: s.strip().startswith("def transcribe_audio("), 0, "def transcribe_audio")
    k = find(L, lambda s: s.strip() == "import os", t, "import os in transcribe_audio")
    ind = indent_of(L[k])
    L[k + 1:k + 1] = [
        ind + "from backend.privacy import gateway as _privacy",
        ind + "if not _privacy.external_allowed():",
        ind + "    _privacy.note_external_blocked()",
        ind + "    return ProcessedContent(",
        ind + '        content_type=ContentType.AUDIO, text="", original=filename, success=False,',
        ind + '        error="Privacy policy blocked cloud transcription (audio cannot be redacted). "',
        ind + '              "Allow cloud models or use local speech-to-text.")',
    ]


edit(PROC, processor, "_VISION_FAIL", "backend/multimodal/processor.py")


# ------------------------------------------------------------------ other callers
def add_private(call_anchor, tok_prefix, label):
    def fn(L):
        c = find(L, lambda s: call_anchor in s, 0, call_anchor)
        t = find(L, lambda s: s.strip().startswith(tok_prefix), c, tok_prefix)
        L.insert(t + 1, indent_of(L[t]) + "private=True,")
    return fn


edit(ORCH, add_private("text = router.generate_with_image(", "max_tokens=1024,", "orch"),
     "private=True,", "backend/orchestrator.py")
edit(IMGEN, add_private("raw = get_router().generate_with_image(", "max_tokens=120,", "imgen"),
     "private=True,", "backend/image_generator.py")
edit(IMGR, add_private("raw = get_router().generate_with_image(", "max_tokens=120,", "imgr"),
     "private=True,", "backend/routers/images.py")

TEST = r'''"""Every cloud image/audio path needs consent: user photos are never sent or trained on silently."""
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
'''
if not NEWTEST.exists():
    NEWTEST.write_text(TEST, encoding="utf-8")
    print("created tests/test_image_callers_private.py")

print("OK - now run: python -m pytest tests -q")
