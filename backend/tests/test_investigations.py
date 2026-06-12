"""End-to-end investigation workflow + remaining CRUD coverage."""


def _seed_flagged(client, admin_headers):
    c = client.post(
        "/api/v1/customers", headers=admin_headers,
        json={"full_name": "Sam Spade", "date_of_birth": "1980-05-05", "email": "sam@x.com",
              "phone": "+15551234", "address": "9 Noir Ave", "national_id": "NID-900"},
    )
    customer_id = c.json()["id"]
    a = client.post(
        "/api/v1/accounts", headers=admin_headers,
        json={"customer_id": customer_id, "account_type": "business", "initial_deposit": 30000},
    )
    account_id = a.json()["id"]
    t = client.post(
        "/api/v1/transactions", headers=admin_headers,
        json={"account_id": account_id, "amount": 20000, "transaction_type": "transfer",
              "merchant": "CryptoX", "country": "RU", "device_info": "rogue"},
    )
    return customer_id, account_id, t.json()


def test_full_investigation_lifecycle(client, admin_headers, analyst_headers):
    _, _, txn = _seed_flagged(client, admin_headers)
    assert txn["prediction"]["risk_level"] in ("high", "critical")

    invs = client.get("/api/v1/investigations", headers=analyst_headers).json()
    assert len(invs) >= 1
    inv_id = invs[0]["id"]

    # Assign to self
    r = client.post(f"/api/v1/investigations/{inv_id}/assign", headers=analyst_headers)
    assert r.status_code == 200
    assert r.json()["status"] == "in_progress"

    # Add a note
    r = client.post(f"/api/v1/investigations/{inv_id}/notes", headers=analyst_headers,
                    json={"note": "Reviewed device + geo mismatch."})
    assert r.status_code == 200
    assert "geo mismatch" in r.json()["notes"]

    # Resolve as confirmed fraud
    r = client.put(f"/api/v1/investigations/{inv_id}", headers=analyst_headers,
                   json={"status": "confirmed_fraud", "resolution": "Account compromised."})
    assert r.status_code == 200
    assert r.json()["status"] == "confirmed_fraud"
    assert r.json()["resolved_at"] is not None

    # Underlying transaction should now be blocked
    tx_id = txn["id"]
    tx = client.get(f"/api/v1/transactions/{tx_id}", headers=admin_headers).json()
    assert tx["status"] == "blocked"


def test_alert_assignment_and_status(client, admin_headers, analyst_headers):
    _seed_flagged(client, admin_headers)
    alerts = client.get("/api/v1/alerts", headers=analyst_headers).json()
    alert_id = alerts[0]["id"]

    # Need a real user id to assign — use the analyst's own profile
    me = client.get("/api/v1/auth/me", headers=analyst_headers).json()
    r = client.patch(f"/api/v1/alerts/{alert_id}/assign", headers=analyst_headers,
                     json={"assigned_to": me["id"]})
    assert r.status_code == 200
    assert r.json()["status"] == "assigned"

    r = client.patch(f"/api/v1/alerts/{alert_id}/status", headers=analyst_headers,
                     json={"status": "in_review"})
    assert r.json()["status"] == "in_review"


def test_customer_update_and_account_freeze(client, admin_headers):
    c = client.post(
        "/api/v1/customers", headers=admin_headers,
        json={"full_name": "Nina Net", "date_of_birth": "1992-02-02", "email": "nina@x.com",
              "phone": "+15559999", "address": "2 Web St", "national_id": "NID-222"},
    ).json()
    r = client.put(f"/api/v1/customers/{c['id']}", headers=admin_headers,
                   json={"kyc_verified": True, "phone": "+15550001"})
    assert r.status_code == 200
    assert r.json()["kyc_verified"] is True

    a = client.post("/api/v1/accounts", headers=admin_headers,
                    json={"customer_id": c["id"], "account_type": "savings"}).json()
    r = client.patch(f"/api/v1/accounts/{a['id']}/status", headers=admin_headers,
                     json={"status": "frozen"})
    assert r.json()["status"] == "frozen"

    # Fetch single account
    assert client.get(f"/api/v1/accounts/{a['id']}", headers=admin_headers).status_code == 200


def test_dashboard_charts_and_audit_log(client, admin_headers):
    _seed_flagged(client, admin_headers)
    charts = client.get("/api/v1/dashboard/charts", headers=admin_headers)
    assert charts.status_code == 200
    assert "risk_distribution" in charts.json()

    logs = client.get("/api/v1/audit-logs", headers=admin_headers)
    assert logs.status_code == 200
    assert len(logs.json()) >= 1
