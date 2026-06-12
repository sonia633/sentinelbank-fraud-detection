"""Authentication and RBAC tests."""


def test_register_and_login(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "u1@bank.com", "full_name": "User One",
              "password": "Passw0rd!", "role": "bank_employee"},
    )
    assert r.status_code == 201
    assert r.json()["email"] == "u1@bank.com"

    r = client.post("/api/v1/auth/login", data={"username": "u1@bank.com", "password": "Passw0rd!"})
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body and "refresh_token" in body


def test_duplicate_registration_rejected(client):
    payload = {"email": "dup@bank.com", "full_name": "Dup", "password": "Passw0rd!", "role": "auditor"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert client.post("/api/v1/auth/register", json=payload).status_code == 409


def test_login_wrong_password(client):
    client.post("/api/v1/auth/register",
                json={"email": "x@bank.com", "full_name": "Xan Doe", "password": "Passw0rd!", "role": "auditor"})
    r = client.post("/api/v1/auth/login", data={"username": "x@bank.com", "password": "wrong"})
    assert r.status_code == 401


def test_refresh_token_flow(client):
    client.post("/api/v1/auth/register",
                json={"email": "r@bank.com", "full_name": "Rob Roy", "password": "Passw0rd!", "role": "auditor"})
    tokens = client.post("/api/v1/auth/login", data={"username": "r@bank.com", "password": "Passw0rd!"}).json()
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 200
    assert r.json()["access_token"]


def test_me_requires_auth(client):
    assert client.get("/api/v1/auth/me").status_code == 401


def test_rbac_forbids_unprivileged(client, analyst_headers):
    # Fraud analysts cannot create customers (employee/admin only)
    r = client.post(
        "/api/v1/customers",
        headers=analyst_headers,
        json={"full_name": "Jane", "date_of_birth": "1990-01-01", "email": "j@x.com",
              "phone": "+1555", "address": "1 St", "national_id": "NID-1"},
    )
    assert r.status_code == 403
