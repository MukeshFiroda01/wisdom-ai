#!/usr/bin/env python3
"""Patch 04 - route task_verifier.py (screenshot verification) through AIRouter, privately.

Screenshots show everything on your screen, so:
  * router.generate_with_image gets a `private` flag: needs explicit cloud consent, and the
    result is never saved as training data
  * task_verifier uses that flag instead of calling a provider directly

Run from repo root. Idempotent, anchor-based (paren counting, no exact-string blocks).
"""
import py_compile
import re
import sys
from pathlib import Path

ROOT = Path.cwd()
ROUTER = ROOT / "backend" / "providers" / "router.py"
TV = ROOT / "task_verifier.py"
GUARD = ROOT / "tests" / "test_no_direct_provider_calls.py"
NEWTEST = ROOT / "tests" / "test_task_verifier.py"
HOST = "api." + "groq.com"


def die(msg):
    print("PATCH FAILED:", msg)
    sys.exit(1)


def find(L, pred, start=0, what=""):
    for i in range(start, len(L)):
        if pred(L[i]):
            return i
    die("anchor not found: " + what)


for f in (ROUTER, TV):
    if not f.exists():
        die(f"run from repo root ({f.name} not found)")

# ---------------------------------------------------------------- router.py
rs = ROUTER.read_text(encoding="utf-8")
if "private:     bool  = False" in rs:
    print("router.py already patched - skipping")
else:
    L = rs.split("\n")
    d = find(L, lambda s: s.strip().startswith("def generate_with_image("), 0, "def generate_with_image")
    dom = find(L, lambda s: s.strip().startswith("domain:"), d, "domain param")
    L.insert(dom + 1, "        private:     bool  = False,")

    mt = find(L, lambda s: "max_tok = max_tokens or cfg.providers.max_tokens" in s, d, "max_tok line")
    L[mt + 1:mt + 1] = [
        "",
        "        if private and not _privacy.external_allowed():",
        "            _privacy.note_external_blocked()",
        '            return ("\\U0001F512 Privacy policy (" + _privacy.policy() + ") blocked cloud vision for this "',
        '                    "private image. Screenshots are never sent to cloud models without consent.")',
    ]

    t = find(L, lambda s: s.strip().startswith("self.teacher.process("), mt, "teacher.process call")
    depth, e = 0, t
    while True:
        depth += L[e].count("(") - L[e].count(")")
        if depth <= 0:
            break
        e += 1
    block = ["    " + x if x.strip() else x for x in L[t:e + 1]]
    L[t:e + 1] = ["                if not private:  # private images (screenshots) are never training data"] + block
    ROUTER.write_text("\n".join(L), encoding="utf-8")
    print("patched backend/providers/router.py")
py_compile.compile(str(ROUTER), doraise=True)

# ------------------------------------------------------------ task_verifier.py
ts = TV.read_text(encoding="utf-8")
if "_VISION_FAIL" in ts:
    print("task_verifier.py already patched - skipping")
else:
    L = ts.split("\n")

    # drop the direct-provider constants and the httpx import
    for pat in ("_GROQ_KEY ", "_GROQ_VISION_URL", "_VISION_MODEL", "import httpx"):
        i = find(L, lambda s, p=pat: s.startswith(p), 0, pat)
        if pat == "_VISION_MODEL":
            L[i:i + 1] = [
                '_VISION_FAIL     = ("\\U0001F512", "\\U0001F50C", "\\u26a0", "I\'m unable")',
            ]
        else:
            del L[i]

    # replace _ask_vision body
    a = find(L, lambda s: s.startswith("def _ask_vision("), 0, "def _ask_vision")
    b = find(L, lambda s: s.startswith("def ") or s.startswith("class "), a + 1, "end of _ask_vision")
    while b > a and not L[b - 1].strip():
        b -= 1
    NEW = '''def _vision_available() -> bool:
    try:
        from backend.providers.router import get_router  # noqa: F401
        return True
    except Exception as e:
        logger.debug(f"AIRouter unavailable for verification: {e}")
        return False


def _ask_vision(b64: str, prompt: str, max_tokens: int = 200) -> str:
    """Ask a vision model about a screenshot via AIRouter.

    Screenshots are private: cloud vision needs explicit consent and the answer is never
    stored as training data. Returns "" when blocked or unavailable (callers handle that).
    """
    if not b64:
        return ""
    try:
        from backend.providers.router import get_router
        text = (get_router().generate_with_image(
            prompt, base64.b64decode(b64), mime_type="image/jpeg", task_type="vision",
            temperature=0.1, max_tokens=max_tokens, domain="screen", private=True) or "").strip()
    except Exception as e:
        logger.debug(f"Vision error: {e}")
        return ""
    if not text or text.startswith(_VISION_FAIL):
        return ""
    return text'''.split("\n")
    L[a:b] = NEW

    # verify_task: key check -> availability check
    k = find(L, lambda s: s.strip() == "if not _GROQ_KEY:", 0, "if not _GROQ_KEY (verify_task)")
    L[k] = L[k].replace("not _GROQ_KEY", "not _vision_available()")
    r = find(L, lambda s: "GROQ_API_KEY not set" in s, k, "GROQ_API_KEY reason")
    L[r] = re.sub(r'"reason":\s*"[^"]*"',
                  '"reason":  "No vision model available -- verification skipped, trusting action result"', L[r])

    new = "\n".join(L)
    if HOST in new or "_GROQ_KEY" in new or "httpx" in new:
        die("leftover provider code in task_verifier.py")
    TV.write_text(new, encoding="utf-8")
    print("patched task_verifier.py")
py_compile.compile(str(TV), doraise=True)

# ---------------------------------------------------------------- guard + tests
if GUARD.exists():
    g = GUARD.read_text(encoding="utf-8")
    g2 = re.sub(r'\s*"task_verifier\.py",', "", g)
    if g2 != g:
        GUARD.write_text(g2, encoding="utf-8")
        py_compile.compile(str(GUARD), doraise=True)
        print("removed task_verifier.py from KNOWN_LEAKS")

TEST = '''"""task_verifier: screenshots go through AIRouter as PRIVATE images; failures never leak out."""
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
    "\\U0001F512 Privacy policy (consent) blocked cloud vision for this private image.",
    "\\u26a0\\ufe0f something",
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
    _use(monkeypatch, FakeRouter("\\U0001F512 blocked"))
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
    assert out.startswith("\\U0001F512") and learned == []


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
'''
if not NEWTEST.exists():
    NEWTEST.write_text(TEST, encoding="utf-8")
    print("created tests/test_task_verifier.py")

print("OK - now run: python -m pytest tests -q")
