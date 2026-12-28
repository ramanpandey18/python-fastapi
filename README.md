# Python FastAPI

FastAPI practice projects, collected from `~/Documents/python/fastapi/` so they can be pushed and revised from one repository. Each subfolder is an independent project with its own dependencies — create a venv inside the project you want to run.

## Projects

| Project | What it is | Run |
|---------|------------|-----|
| `backend-engine/` | Notification backend (API, worker, producer/replayer, Redis/RabbitMQ/Postgres via compose). See its own `README.md`. | `pip install -r requirements.txt`, copy `.env.example`-style env vars into a local `.env` (never commit `.env`), then follow its README / `docker-compose.yml` |
| `tradeflow/` | Single-file FastAPI app (`main.py`, FastAPI + Pydantic) | `pip install fastapi uvicorn`, then `uvicorn main:app --reload` |
| `url-shortener/` | Single-file URL shortener (FastAPI, in-memory store) | `pip install -r requirements.txt` (or `pip install fastapi uvicorn`), then `uvicorn main:app --reload` |
| `rate-limiter/` | Single-file rate limiter middleware (FastAPI, in-memory per-IP counter, 5 requests/60s) | `pip install -r requirements.txt`, then `uvicorn main:app --reload` |
| `exchange-core/` | Mini limit-order exchange (FastAPI, PostgreSQL, Redis, RabbitMQ). See its own `README.md`. Copied here from its standalone repo [ramanpandey18/orderbook](https://github.com/ramanpandey18/orderbook) for now — cleanup/consolidation pending. | See `exchange-core/README.md` (Docker Compose or local Python; needs PostgreSQL) |

Example for the single-file apps:

```bash
cd tradeflow        # or url-shortener
python3 -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn
uvicorn main:app --reload
```

Local workspace notes: virtual environments (`.venv/`/`venv/`), `.env` files, and caches are git-ignored and must be recreated locally. The originals of these projects also remain under `~/Documents/python/fastapi/`; this repository is the pushed copy.

## Not included

- The shared `fastapi/venv/` and `exchange-core.zip` from the old local folder — local artefacts, not source.
- `exchange-core/.venv`, `exchange-core/.env`, caches, and its `.git` history — the copy here is source-only; its git history remains in the `orderbook` repository above.
