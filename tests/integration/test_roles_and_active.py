# tests/integration/test_roles_and_active.py
from __future__ import annotations

from tests.integration.conftest import API, bearer, auth_token

def test_add_roles_and_active_context(client, auth_token):
    # add multiple roles
    r = client.post(
        f"{API}/me/roles",
        headers=bearer(auth_token),
        json={"roles": ["parent", "vet"]},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data.get("roles"), list)
    role_vals = {item["role"] for item in data["roles"]}
    assert {"parent", "vet"} <= role_vals

    # set active role = parent
    r = client.post(
        f"{API}/me/active",
        headers=bearer(auth_token),
        json={"role": "parent"},
    )
    assert r.status_code == 200, r.text
    active = r.json().get("active")
    assert isinstance(active, dict) and active.get("role") == "parent"

def test_switch_active_role(client, auth_token):
    # ensure 'vet' exists first (idempotent ensure on backend)
    r = client.post(
        f"{API}/me/roles",
        headers=bearer(auth_token),
        json={"roles": ["vet"]},
    )
    assert r.status_code == 200

    # switch active role = vet
    r = client.post(
        f"{API}/me/active",
        headers=bearer(auth_token),
        json={"role": "vet"},
    )
    assert r.status_code == 200
    active = r.json().get("active")
    assert isinstance(active, dict) and active.get("role") == "vet"
