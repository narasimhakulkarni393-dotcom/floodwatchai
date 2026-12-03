"""Tests for unsubscribe signing, mocked Firebase verification, and i18n completeness."""

import json
from pathlib import Path
from unittest.mock import patch

from backend.auth import create_unsubscribe_token, verify_firebase_token, verify_unsubscribe_token


def test_unsubscribe_token_roundtrip():
    token = create_unsubscribe_token(42)
    assert verify_unsubscribe_token(token) == 42


def test_firebase_token_mocked(monkeypatch):
    from backend.config import get_settings

    monkeypatch.setattr(get_settings(), "firebase_project_id", "demo-proj")
    monkeypatch.setattr(get_settings(), "firebase_credentials_path", "")
    claims = {"sub": "abc", "email": "a@b.com", "iss": "https://securetoken.google.com/demo-proj"}
    with patch("backend.auth.google_id_token.verify_firebase_token", return_value=claims):
        assert verify_firebase_token("fake-jwt")["sub"] == "abc"


def _shape(x, path=""):
    """Yield (path, type) for every leaf so en/kn structures can be compared."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield from _shape(v, f"{path}.{k}")
    elif isinstance(x, list):
        yield path, f"list{len(x)}"
        for i, v in enumerate(x):
            yield from _shape(v, f"{path}.{i}")
    else:
        yield path, type(x).__name__


def test_i18n_en_kn_completeness():
    i18n_dir = Path(__file__).resolve().parents[1] / "frontend" / "i18n"
    en = json.loads((i18n_dir / "en.json").read_text(encoding="utf-8"))
    kn = json.loads((i18n_dir / "kn.json").read_text(encoding="utf-8"))
    assert dict(_shape(en)) == dict(_shape(kn))
    for path, _ in _shape(kn):
        leaf = kn
        for part in path.strip(".").split("."):
            leaf = leaf[int(part)] if isinstance(leaf, list) else leaf[part]
        if isinstance(leaf, str):
            assert leaf.strip(), f"Empty Kannada translation: {path}"
