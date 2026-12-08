"""Authentication, RBAC authorization, and password reset tests."""

from tests.conftest import auth_headers


def test_login_refresh_and_me(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "super@govza.example", "password": "TestSuperPass!123"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["user"]["role"] == "super_admin"

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "super@govza.example"

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": data["refresh_token"]})
    assert refreshed.status_code == 200
    assert "access_token" in refreshed.json()


def test_invalid_login_rejected(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "super@govza.example", "password": "WrongPassword!"},
    )
    assert resp.status_code == 401


def test_rbac_permissions_enforced(client):
    # Unauthenticated blocked
    assert client.get("/api/v1/admin/overview").status_code == 401

    # Support agent can view cases, cannot edit services or system settings
    agent_hdrs = auth_headers(client, "agent@govza.example", "AgentPass!123")
    assert client.get("/api/v1/admin/cases", headers=agent_hdrs).status_code == 200
    assert client.put("/api/v1/admin/settings/agent", json={"greeting": "Hi"}, headers=agent_hdrs).status_code == 403
    assert client.get("/api/v1/auth/users", headers=agent_hdrs).status_code == 403

    # Admin can manage services/knowledge, cannot create users or update system settings
    admin_hdrs = auth_headers(client, "admin@govza.example", "AdminPass!123")
    assert client.get("/api/v1/admin/services", headers=admin_hdrs).status_code == 200
    assert client.get("/api/v1/auth/users", headers=admin_hdrs).status_code == 403

    # Super admin has full access
    super_hdrs = auth_headers(client, "super@govza.example", "TestSuperPass!123")
    assert client.get("/api/v1/auth/users", headers=super_hdrs).status_code == 200
    assert client.get("/api/v1/admin/audit-logs", headers=super_hdrs).status_code == 200


def test_password_reset_flow(client):
    req = client.post("/api/v1/auth/password-reset-request", json={"email": "admin@govza.example"})
    assert req.status_code == 200
    token = req.json()["dev_reset_token"]

    confirm = client.post(
        "/api/v1/auth/password-reset-confirm",
        json={"email": "admin@govza.example", "reset_token": token, "new_password": "NewAdminPass!456"},
    )
    assert confirm.status_code == 200

    login_new = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@govza.example", "password": "NewAdminPass!456"},
    )
    assert login_new.status_code == 200
