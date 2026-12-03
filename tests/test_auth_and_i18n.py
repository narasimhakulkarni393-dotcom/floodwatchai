"""Tests for unsubscribe signing, mocked Firebase verification, and i18n completeness."""

import json
from pathlib import Path
from unittest.mock import patch

from backend.auth import create_unsubscribe_token, verify_firebase_token, verify_unsubscribe_token


def test_unsubscribe_token_roundtrip():
    token = create_unsubscribe_token(42)
    assert verify_unsubscribe_token(token) == 42


def test_firebase_token_mocked():
    with patch("backend.auth.firebase_auth.verify_id_token", return_value={"uid": "abc", "email": "a@b.com"}):
        claims = verify_firebase_token("fake-jwt")
        assert claims["uid"] == "abc"


def test_i18n_en_kn_completeness():
    i18n_dir = Path(__file__).resolve().parents[1] / "frontend" / "i18n"
    en = json.loads((i18n_dir / "en.json").read_text(encoding="utf-8"))
    kn = json.loads((i18n_dir / "kn.json").read_text(encoding="utf-8"))
    assert set(en.keys()) == set(kn.keys())
    for k, v in kn.items():
        assert v.strip(), f"Empty Kannada translation for key: {k}"
