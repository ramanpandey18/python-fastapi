#!/usr/bin/env python3
"""Live smoke test for mini-exchange (exchange-core).

=====================================================================
HOW TO RUN
=====================================================================
Prerequisites (one time):
    1. Docker infra up:        docker compose up -d postgres redis rabbitmq
    2. App venv ready:          source .venv/bin/activate
                                pip install -e ".[dev]"   (once per venv)
    3. DB migrated:             alembic upgrade head

Run it (from the exchange-core/ directory, venv active):
    python scripts/smoke_test.py

That is the normal mode: the script starts its OWN uvicorn API
(--workers 1, port 8000) and outbox worker, runs the checks, then
stops both processes again. Port 8000 and the worker metrics port
9101 must be free — stop any local uvicorn / compose api first.

If you already started the API + worker yourself, reuse them with:
    python scripts/smoke_test.py --external
(then nothing is started/stopped by the script; the processes you
started keep running afterwards).

=====================================================================
WHAT IT DOES
=====================================================================
End-to-end sanity check of the real processes (NOT the pytest suite,
which runs in-process against the exchange_test DB):

  1. Starts uvicorn + outbox publisher (unless --external) and waits
     for GET /health/ready to report database/redis/rabbitmq ok.
  2. Creates two throwaway users (unique emails per run): a seller
     and a buyer. Registers + logs in via the real /auth endpoints.
  3. Funds them with demo deposits (Idempotency-Key on every deposit).
  4. Seller places SELL 0.05 BTC @ 99000  -> status OPEN.
  5. Buyer places crossing BUY 0.05 BTC @ 100000 (Idempotency-Key)
     -> status FILLED, traded at the maker's price (99000).
  6. Asserts: latest trade price/qty, buyer BTC balance = 0.05,
     buyer INR debited by exactly qty * 99000.
  7. Polls the DB outbox_events table until the OrderPlaced /
     TradeExecuted events for these orders show published_at set
     (proves the worker process is draining to RabbitMQ).

Data note: this runs against the DEV database (DATABASE_URL), so
each run ADDS users/orders/trades/ledger rows there — entries persist
by design, nothing is deleted. Use a throwaway database if you want
a clean slate.

Exit code: 0 = PASS, non-zero = FAIL (with the failing step printed).
=====================================================================
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "http://127.0.0.1:8000"
HEALTH_TIMEOUT = 30
OUTBOX_TIMEOUT = 15


def http(method, path, body=None, token=None, idem=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if idem:
        headers["Idempotency-Key"] = idem
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE_URL + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read() or b"null")


def wait_ready(proc=None):
    deadline = time.time() + HEALTH_TIMEOUT
    while time.time() < deadline:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f"API process exited early with code {proc.returncode}; see /tmp/exchange-smoke-api.log")
        try:
            status, body = http("GET", "/health/ready")
            if status == 200 and body.get("status") == "ok":
                return body
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError("API did not become ready within timeout; see /tmp/exchange-smoke-api.log")


def make_user(name, suffix):
    email = f"smoke-{name}-{suffix}@example.com"
    password = "strong-pass-123"
    status, body = http("POST", "/auth/register", {"name": name, "email": email, "password": password})
    assert status in (201, 409), f"register {name} failed: {status} {body}"
    status, body = http("POST", "/auth/token", {"email": email, "password": password})
    assert status == 200, f"login {name} failed: {status} {body}"
    return body["access_token"]


def check_outbox_published(order_ids, trade_id):
    """Poll outbox_events until this run's events are published by the worker.

    OrderPlaced rows use aggregate_type='order' / aggregate_id=<order id>;
    TradeExecuted rows use aggregate_type='trade' / aggregate_id=<trade id>.
    """
    sys.path.insert(0, str(PROJECT_ROOT))
    from sqlalchemy import create_engine, text

    from app.core.config import settings

    engine = create_engine(settings.database_url)
    ids = [str(i) for i in order_ids]
    deadline = time.time() + OUTBOX_TIMEOUT
    found = {}
    while time.time() < deadline:
        with engine.connect() as conn:
            placed = conn.execute(
                text(
                    "SELECT count(*) FROM outbox_events "
                    "WHERE aggregate_type = 'order' AND aggregate_id = ANY(:ids) "
                    "AND event_type = 'OrderPlaced' AND published_at IS NOT NULL"
                ),
                {"ids": ids},
            ).scalar()
            traded = conn.execute(
                text(
                    "SELECT count(*) FROM outbox_events "
                    "WHERE aggregate_type = 'trade' AND aggregate_id = :tid "
                    "AND event_type = 'TradeExecuted' AND published_at IS NOT NULL"
                ),
                {"tid": str(trade_id)},
            ).scalar()
        found = {"OrderPlaced": placed, "TradeExecuted": traded}
        if placed >= 2 and traded >= 1:
            return found
        time.sleep(0.5)
    raise AssertionError(f"outbox events not published in time (found: {found}); is the worker running?")


def main():
    parser = argparse.ArgumentParser(description="mini-exchange live smoke test")
    parser.add_argument(
        "--external",
        action="store_true",
        help="API + worker are already running; don't start/stop them (script only runs checks)",
    )
    args = parser.parse_args()

    processes = []
    try:
        if not args.external:
            # Refuse to race an already-running server: its uvicorn would fail
            # to bind :8000 and health checks would silently hit THAT process.
            import socket

            for port in (8000, 9101):
                with socket.socket() as sock:
                    if sock.connect_ex(("127.0.0.1", port)) == 0:
                        raise SystemExit(
                            f"port {port} is already in use — stop your uvicorn/worker, "
                            "or re-run with --external to test against the running server"
                        )
            api_log = open("/tmp/exchange-smoke-api.log", "w")
            worker_log = open("/tmp/exchange-smoke-worker.log", "w")
            processes.append(
                subprocess.Popen(
                    [sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8000", "--workers", "1"],
                    cwd=PROJECT_ROOT, stdout=api_log, stderr=subprocess.STDOUT,
                )
            )
            processes.append(
                subprocess.Popen(
                    [sys.executable, "-m", "app.workers.outbox_publisher"],
                    cwd=PROJECT_ROOT, stdout=worker_log, stderr=subprocess.STDOUT,
                )
            )
            print("started uvicorn + outbox worker (logs: /tmp/exchange-smoke-{api,worker}.log)")

        health = wait_ready(proc=processes[0] if processes else None)
        print("health ready:", health)

        suffix = f"{int(time.time())}-{os.getpid()}"
        seller = make_user("Seller", suffix)
        buyer = make_user("Buyer", suffix)
        print("users created + logged in")

        status, body = http("POST", "/accounts/BTC/deposits", {"amount": "1"}, seller, f"smoke-sell-btc-{suffix}")
        assert status == 201, f"seller deposit failed: {status} {body}"
        status, body = http("POST", "/accounts/INR/deposits", {"amount": "10000000"}, buyer, f"smoke-buy-inr-{suffix}")
        assert status == 201, f"buyer deposit failed: {status} {body}"
        print("deposits ok")

        status, markets = http("GET", "/markets")
        assert status == 200, f"markets failed: {status} {markets}"
        market_id = next(m["id"] for m in markets if m["symbol"] == "BTC-INR")

        status, sell = http("POST", f"/markets/{market_id}/orders", {"side": "SELL", "qty": "0.05", "price": "99000"}, seller)
        assert status == 201 and sell["status"] == "OPEN", f"sell order failed: {status} {sell}"
        status, buy = http(
            "POST", f"/markets/{market_id}/orders",
            {"side": "BUY", "qty": "0.05", "price": "100000"}, buyer, f"smoke-buy-{suffix}",
        )
        assert status == 201 and buy["status"] == "FILLED", f"buy order failed: {status} {buy}"
        print(f"trade filled: sell order {sell['id']} @99000, buy order {buy['id']} @100000 (maker price)")

        status, trades = http("GET", f"/markets/{market_id}/trades?limit=5")
        assert status == 200 and trades, f"trades failed: {status} {trades}"
        latest = trades[0]
        assert latest["buy_order_id"] == buy["id"] and latest["sell_order_id"] == sell["id"], latest
        assert str(latest["price"]).startswith("99000"), f"expected maker price 99000, got {latest['price']}"
        print("latest trade:", latest)

        status, accounts = http("GET", "/accounts", token=buyer)
        assert status == 200, f"accounts failed: {status} {accounts}"
        by_asset = {a["asset"]: a for a in accounts}
        assert by_asset["BTC"]["balance"] == "0.05000000", by_asset
        # 10,000,000 deposited - 0.05 * 99,000 = 9,995,050 remaining
        assert by_asset["INR"]["balance"] == "9995050.00000000", by_asset
        print("buyer balances ok:", {k: v["balance"] for k, v in by_asset.items()})

        published = check_outbox_published([sell["id"], buy["id"]], latest["id"])
        print("outbox published:", published)
        print("\nSMOKE TEST PASS")
        return 0
    finally:
        for proc in processes:
            proc.terminate()
        for proc in processes:
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
