"""Shared test config.

Existing router/API tests exercise routing mechanics with provider keys set (many wipe os.environ),
so they run with cloud consent granted through the request-scoped consent context.
Privacy-policy behaviour is tested explicitly in test_privacy_gateway.py, whose fixture resets
consent to "unset" to test the real default (consent required).
"""
import os  # noqa: F401

# Tests must never depend on the developer's real .env: keys in it change auth/routing
# behaviour and make 'no keys configured' tests fail. Must run before backend imports.
try:
    import dotenv as _dotenv
    _dotenv.load_dotenv = lambda *a, **k: False
except Exception:
    pass

import pytest

from backend.privacy import gateway as _privacy


@pytest.fixture(autouse=True)
def _grant_cloud_consent_for_legacy_tests():
    token = _privacy.set_cloud_consent(True)
    yield
    _privacy.reset_cloud_consent(token)
