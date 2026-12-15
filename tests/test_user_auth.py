from dataclasses import replace
from time import time
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
import jwt
import pytest

from azure_app import app
from mg_receipt_api.app.core import auth
from mg_receipt_api.app.integrations import supabase_auth
from mg_receipt_api.app.modules.users import router


@pytest.fixture
def identity(monkeypatch):
    issuer = "https://synthetic.example/auth/v1"
    user_id = str(uuid4())
    signer = ec.generate_private_key(ec.SECP256R1())
    jwk = jwt.PyJWK(jwt.algorithms.ECAlgorithm.to_jwk(signer.public_key(), as_dict=True))
    keys = SimpleNamespace(get_signing_key_from_jwt=lambda _: jwk)
    monkeypatch.setattr(supabase_auth, "signing_keys", lambda _: keys)
    monkeypatch.setattr(auth, "settings", replace(auth.settings, supabase_url="https://synthetic.example"))

    def token(*, alternate_key=False, **overrides):
        claims = {"iss": issuer, "sub": user_id, "aud": "authenticated",
                  "role": "authenticated", "exp": int(time()) + 600}
        key = ec.generate_private_key(ec.SECP256R1()) if alternate_key else signer
        return jwt.encode(claims | overrides, key, algorithm="ES256")

    return user_id, token


@pytest.mark.parametrize("overrides", [
    {"exp": 1}, {"aud": "other"}, {"iss": "https://other.example"},
    {"role": "service_role"}, {"is_anonymous": True}, {"alternate_key": True},
])
def test_invalid_token(identity, overrides):
    _, token = identity
    response = TestClient(app).get("/api/v1/me", headers={"Authorization": f"Bearer {token(**overrides)}"})
    assert response.status_code == 401


def test_missing_token():
    assert TestClient(app).get("/api/v1/me").status_code == 401


@pytest.mark.parametrize("role", ["owner", "admin"])
def test_profile_requires_active_membership(identity, monkeypatch, role):
    user_id, token = identity
    connection = MagicMock()
    monkeypatch.setattr(router, "get_connection", connection)
    cursor = connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
    client = TestClient(app, headers={"Authorization": f"Bearer {token()}"})
    cursor.fetchall.return_value = []
    assert client.get("/api/v1/me").status_code == 403
    business_id = str(uuid4())
    cursor.fetchall.return_value = [
        {"id": business_id, "name": "Synthetic", "role": role, "full_name": "Test User"},
    ]
    response = client.get("/api/v1/me")
    assert response.status_code == 200
    assert response.json() == {
        "id": user_id, "full_name": "Test User",
        "memberships": [{"id": business_id, "name": "Synthetic", "role": role}],
    }
    assert cursor.execute.call_args.args[1] == (user_id,)
