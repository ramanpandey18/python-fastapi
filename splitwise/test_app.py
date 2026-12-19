# Raw smoke tests for the 3 endpoints. Run: pytest -q
# Note: `expense` in app.py is a single global object, so tests share state
# and run in file order (pytest runs top-to-bottom).

from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_initial_balances():
    r = client.get("/balances")
    assert r.status_code == 200
    assert r.json() == {"1": 0, "2": 0, "3": 0, "4": 0}


def test_add_expense():
    r = client.post(
        "/expenses",
        json={"paidBy": 1, "amount": 400, "participants": [1, 2, 3, 4]},
    )
    assert r.status_code == 200
    assert r.json() == {"success": True}

    # original logic: 400/4 = 100; payer(1) += 100 * 3, others -= 100
    assert client.get("/balances").json() == {"1": 300, "2": -100, "3": -100, "4": -100}


def test_add_expense_invalid_paid_by_returns_false():
    # original logic returns False for unknown paidBy — preserved as-is
    r = client.post(
        "/expenses",
        json={"paidBy": 99, "amount": 400, "participants": [1, 2]},
    )
    assert r.status_code == 200
    assert r.json() == {"success": False}


def test_transactions():
    r = client.get("/transactions/1")
    assert r.status_code == 200
    assert len(r.json()["transactions"]) == 1

    # original logic: unknown user -> [] (.get with default)
    assert client.get("/transactions/99").json() == {"transactions": []}


def test_validation_422():
    # Pydantic/FastAPI layer: amount must be a number, paidBy is required
    r = client.post("/expenses", json={"paidBy": 1, "amount": "abc", "participants": [1]})
    assert r.status_code == 422
    r = client.post("/expenses", json={"amount": 100, "participants": [1]})
    assert r.status_code == 422
