from __future__ import annotations

from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core.config import settings
from app.core.exceptions import AppException, ValidationException
from app.services import jira_integration_service
from app.services.jira_integration_service import (
    JiraIntegrationService,
    adf_to_text,
    jira_error_detail,
    text_to_adf,
    verify_forge_token,
)


def test_adf_plain_text_round_trip() -> None:
    source = "First paragraph\n\nLast paragraph"
    assert adf_to_text(text_to_adf(source)) == source


def test_oauth_url_has_signed_user_state(monkeypatch) -> None:
    monkeypatch.setattr(settings, "jira_oauth_client_id", "client-id")
    monkeypatch.setattr(settings, "jira_oauth_client_secret", "client-secret")
    actor = SimpleNamespace(id=uuid4())

    url = JiraIntegrationService(None).oauth_url(actor)
    query = parse_qs(urlparse(url).query)
    claims = jwt.decode(query["state"][0], settings.secret_key, algorithms=["HS256"])

    assert query["client_id"] == ["client-id"]
    assert query["audience"] == ["api.atlassian.com"]
    assert "offline_access" in query["scope"][0]
    assert claims["sub"] == str(actor.id)
    assert claims["type"] == "jira_oauth"


def test_adf_reader_ignores_formatting_nodes() -> None:
    document = {
        "type": "doc",
        "version": 1,
        "content": [{"type": "paragraph", "content": [
            {"type": "text", "text": "CRANE", "marks": [{"type": "strong"}]},
            {"type": "text", "text": " task"},
        ]}],
    }
    assert adf_to_text(document) == "CRANE task"


def test_jira_error_detail_exposes_field_validation_without_request_data() -> None:
    response = httpx.Response(
        400,
        json={"errorMessages": ["Project is required"], "errors": {"assignee": "Cannot assign"}},
    )
    assert jira_error_detail(response) == "Project is required; assignee: Cannot assign"


@pytest.mark.parametrize("state", ["invalid", jwt.encode({"sub": "user", "exp": 1}, "x" * 32, algorithm="HS256")])
def test_invalid_oauth_state_is_validation_error(state) -> None:
    with pytest.raises(ValidationException, match="Invalid or expired Jira OAuth state"):
        JiraIntegrationService(None).complete_oauth("unused-code", state)


@pytest.fixture
def forge_signing_key(monkeypatch):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key(), as_dict=True)
    public_jwk["kid"] = "test-key"
    monkeypatch.setattr(settings, "jira_forge_app_id", "test-forge-app")
    monkeypatch.setattr(jira_integration_service, "_forge_jwks", lambda: {"keys": [public_jwk]})
    return private_key


def test_forge_token_verifies_using_jwk(forge_signing_key) -> None:
    token = jwt.encode(
        {"aud": "test-forge-app", "iss": "forge/invocation-token", "sub": "invocation"},
        forge_signing_key, algorithm="RS256", headers={"kid": "test-key"},
    )
    assert verify_forge_token(token)["sub"] == "invocation"


@pytest.mark.parametrize("claim,value", [("aud", "other-app"), ("iss", "other-issuer"), ("exp", 1)])
def test_forge_token_rejects_invalid_claims(forge_signing_key, claim, value) -> None:
    claims = {"aud": "test-forge-app", "iss": "forge/invocation-token", claim: value}
    token = jwt.encode(claims, forge_signing_key, algorithm="RS256", headers={"kid": "test-key"})
    with pytest.raises(AppException) as exc:
        verify_forge_token(token)
    assert exc.value.status_code == 401
    assert exc.value.code == "INVALID_FORGE_TOKEN"
