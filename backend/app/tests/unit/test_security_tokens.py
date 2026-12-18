"""Token compatibility and validation after migrating to PyJWT."""

from datetime import timedelta

import jwt
import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
    decode_token,
)


def test_access_and_refresh_token_round_trip() -> None:
    access = create_access_token("user-id", extra_claims={"roles": ["reader"]})
    refresh = create_refresh_token("user-id")
    claims = decode_access_token(access)
    assert claims["sub"] == "user-id"
    assert claims["roles"] == ["reader"]
    assert claims["jti"]
    assert decode_refresh_token(refresh)["sub"] == "user-id"


def test_existing_python_jose_token_remains_valid(monkeypatch) -> None:
    monkeypatch.setattr(settings, "secret_key", "test-migration-secret-at-least-32-bytes")
    # Issued by python-jose 3.3.0 with the same HS256 configuration.
    token = (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJzdWIiOiJsZWdhY3ktdXNlciIsInR5cGUiOiJhY2Nlc3MiLCJqdGkiOiJsZWdhY3ktdG9rZW4taWQiLCJpYXQiOjE3MDAwMDAwMDAsIm5iZiI6MTcwMDAwMDAwMCwiZXhwIjo0MTAyNDQ0ODAwfQ."
        "C2yEqJYNHdfVISHs9y9NN_ohurwZkvlgnhskI_6lUTk"
    )
    assert decode_access_token(token)["sub"] == "legacy-user"


@pytest.mark.parametrize("decode,create", [
    (decode_access_token, create_refresh_token),
    (decode_refresh_token, create_access_token),
])
def test_token_types_remain_separate(decode, create) -> None:
    with pytest.raises(HTTPException) as exc:
        decode(create("user-id"))
    assert exc.value.status_code == 401


@pytest.mark.parametrize("token", ["invalid", "", "a.b.c"])
def test_malformed_token_is_unauthorized(token) -> None:
    with pytest.raises(HTTPException) as exc:
        decode_token(token)
    assert exc.value.status_code == 401
    assert exc.value.headers == {"WWW-Authenticate": "Bearer"}


def test_expired_token_is_unauthorized() -> None:
    token = create_access_token("user-id", expires_delta=timedelta(seconds=-10))
    with pytest.raises(HTTPException) as exc:
        decode_access_token(token)
    assert exc.value.status_code == 401


def test_unexpected_signing_algorithm_is_unauthorized(monkeypatch) -> None:
    monkeypatch.setattr(settings, "secret_key", "test-signing-key-" * 4)
    token = jwt.encode({"sub": "user-id"}, settings.secret_key, algorithm="HS384")
    with pytest.raises(HTTPException) as exc:
        decode_token(token)
    assert exc.value.status_code == 401
