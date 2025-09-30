
from __future__ import annotations
import re
import uuid, pytest
from starlette.testclient import TestClient
from app import app

API = "/api/v1"
FIXED_OTP = "123456"

def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="session")
def client() -> TestClient:
    with TestClient(app) as c:
        yield c

# --- seeded user (id=1) - READ-ONLY USE ONLY ---
@pytest.fixture
def phone() -> str:
    return "09840185469"  # seed user phone

@pytest.fixture
def auth_headers(client: TestClient, phone: str) -> dict:
    r = client.post(f"{API}/auth/otp/verify", json={"phone": phone, "otp": FIXED_OTP})
    assert r.status_code == 200, r.text
    return bearer(r.json()["token"])

# back-compat for some tests
@pytest.fixture
def fixed_otp():
    return FIXED_OTP

# --- fresh user for mutation tests ---
@pytest.fixture
def new_phone() -> str:
    return "09" + uuid.uuid4().hex[:10]

@pytest.fixture
def auth_token_new(client: TestClient, new_phone: str) -> str:
    r = client.post(f"{API}/auth/otp/verify", json={"phone": new_phone, "otp": FIXED_OTP})
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture
def auth_token(client: TestClient, phone: str) -> str:
    r = client.post(f"{API}/auth/otp/verify", json={"phone": phone, "otp": FIXED_OTP})
    assert r.status_code == 200, r.text
    token = r.json().get("token")
    assert token, r.json()
    return token

@pytest.fixture
def unique_email():
    """
    Returns a factory that generates RFC-safe unique emails.
    Usage:
        email = unique_email()                          # "user+1a2b3c@example.com"
        email2 = unique_email(prefix="parent")          # "parent+4d5e6f@example.com"
        email3 = unique_email(domain="test.local")      # "user+7a8b9c@test.local"
    """
    def _make(prefix: str = "user", domain: str = "example.com") -> str:
        # normalize & keep it RFC-friendly
        prefix = re.sub(r"[^a-z0-9._-]", "", prefix.lower()) or "user"
        domain = re.sub(r"[^a-z0-9._-]", "", domain.lower()) or "example.com"
        return f"{prefix}+{uuid.uuid4().hex[:8]}@{domain}"
    return _make