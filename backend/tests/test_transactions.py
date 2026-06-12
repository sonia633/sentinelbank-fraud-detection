"""Integration tests: customer -> account -> transaction -> fraud scoring -> alert."""


def _create_customer_and_account(client, headers) -> int:
    c = client.post(
        "/api/v1/customers", headers=headers,
        json={"full_name": "Jane Doe", "date_of_birth": "1990-01-01", "email": "jane@x.com",
              "phone": "+15550000", "address": "1 Main St", "national_id": "NID-100"},
    )
    assert c.status_code == 201
    customer_id = c.json()["id"]
    a = client.post(
        "/api/v1/accounts", headers=headers,
        json={"customer_id": customer_id, "account_type": "current", "initial_deposit": 20000},
    )
    assert a.status_code == 201
    return a.json()["id"]


def test_normal_transaction_is_scored_low(client, admin_headers):
    account_id = _create_customer_and_account(client, admin_headers)
    r = client.post(
        "/api/v1/transactions", headers=admin_headers,
        json={"account_id": account_id, "amount": 75, "transaction_type": "card_payment",
              "merchant": "Coffee", "country": "US"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["prediction"]["risk_level"] == "low"
    assert body["status"] == "completed"


def test_suspicious_transaction_flagged_and_alert_created(client, admin_headers, analyst_headers):
    account_id = _create_customer_and_account(client, admin_headers)
    r = client.post(
        "/api/v1/transactions", headers=admin_headers,
        json={"account_id": account_id, "amount": 18000, "transaction_type": "transfer",
              "merchant": "CryptoX", "country": "RU", "device_info": "new-device"},
    )
    assert r.status_code == 201
    pred = r.json()["prediction"]
    assert pred["risk_level"] in ("high", "critical")

    alerts = client.get("/api/v1/alerts", headers=analyst_headers)
    assert alerts.status_code == 200
    assert len(alerts.json()) >= 1


def test_transaction_on_frozen_account_rejected(client, admin_headers):
    account_id = _create_customer_and_account(client, admin_headers)
    client.patch(f"/api/v1/accounts/{account_id}/status", headers=admin_headers,
                 json={"status": "frozen"})
    r = client.post(
        "/api/v1/transactions", headers=admin_headers,
        json={"account_id": account_id, "amount": 10, "transaction_type": "withdrawal"},
    )
    assert r.status_code == 409


def test_dashboard_stats_endpoint(client, admin_headers):
    account_id = _create_customer_and_account(client, admin_headers)
    client.post("/api/v1/transactions", headers=admin_headers,
                json={"account_id": account_id, "amount": 100, "transaction_type": "deposit"})
    r = client.get("/api/v1/dashboard/stats", headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["total_transactions"] >= 1
