# Splitwise (main_1) + FastAPI — raw practice version

LLD logic from `~/Documents/l-l-d/splitwise/main_1.py`, copied **verbatim** to
`main_1.py` here (verify: `diff ~/Documents/l-l-d/splitwise/main_1.py main_1.py` → no output).
No logic changed, no issue fixed. FastAPI is only the HTTP layer on top.

## Files

| File | What |
|---|---|
| `main_1.py` | Original LLD code, untouched. 3 methods: `addExpense`, `showBalances`, `showTransactions` |
| `app.py` | FastAPI app: routing + Pydantic request object + JSON. Nothing else |
| `test_app.py` | 5 raw tests (TestClient) |
| `requirements.txt` | fastapi, uvicorn (+ httpx/pytest for tests) |

## FastAPI basics you are practising here

- **Routing:** `@app.get(...)` / `@app.post(...)` decorators map URL → function.
- **Path param:** `/transactions/{user_id}` — FastAPI parses/converts it to `int`.
- **Request object:** `AddExpenseRequest(BaseModel)` — JSON body becomes a typed Python object (`req.paidBy`).
- **Validation:** wrong type / missing field → automatic `422`. No constraints added on purpose, so original `addExpense` behaviour (returns `True`/`False`) is unchanged.
- **Response:** returning a `dict` → JSON. `str(uuid)` only converts UUIDs for JSON output.
- **Docs:** interactive Swagger UI at `/docs`, schema at `/openapi.json` (auto-generated).
- **State:** one global `expense = Expense()` in memory — restarts clear it. Same as running `main_1.py` directly.

## Run

```bash
cd ~/Documents/python/python-fastapi/splitwise
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

uvicorn app:app --reload        # or: python app.py
# API:    http://127.0.0.1:8000
# Docs:   http://127.0.0.1:8000/docs
```

## Try it (same flow as the `__main__` demo in main_1.py)

```bash
curl http://127.0.0.1:8000/balances
# {"1":0,"2":0,"3":0,"4":0}

curl -X POST http://127.0.0.1:8000/expenses -H 'Content-Type: application/json' \
  -d '{"paidBy": 1, "amount": 400, "participants": [1, 2, 3, 4]}'
# {"success": true}

curl http://127.0.0.1:8000/balances
# {"1":300.0,"2":-100.0,"3":-100.0,"4":-100.0}

curl http://127.0.0.1:8000/transactions/1
# {"transactions":["<uuid>", ...]}
```

## Test

```bash
pytest -q
```

## Deliberately NOT done (next practice steps, when you want them)

- No `Field(gt=0)` / stricter validation — would change original behaviour.
- `{"success": false}` stays HTTP 200 — mapping it to `400` via `HTTPException` changes semantics.
- No DB, no `response_model`, no routers split, no async (`def` endpoints run in a threadpool; logic is sync).
