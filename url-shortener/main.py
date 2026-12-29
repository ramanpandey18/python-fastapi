import uuid

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

app = FastAPI()

# Built-in MCP support (FastAPI >= 0.169, requires the [mcp] extra):
# mounts a FastMCP server on this same app at /mcp.
mcp = app.mcp()

# In-memory storage
urls = {}


class URLRequest(BaseModel):
    url: str


def _create_short_url(url: str) -> dict:
    """Shared logic used by both the HTTP endpoint and the MCP tool.

    Creating a short URL for a long URL that already has one returns the
    existing code (and preserves its visit count) instead of minting a
    new random code on every call.
    """
    for code, entry in urls.items():
        if entry["url"] == url:
            return {
                "short_code": code,
                "short_url": f"http://localhost:8000/{code}",
            }
    short_code = uuid.uuid4().hex[:6]
    urls[short_code] = {"url": url, "visits": 0}
    return {
        "short_code": short_code,
        "short_url": f"http://localhost:8000/{short_code}",
    }


# 1. Create short URL
@app.post("/create")
def create_url(request: URLRequest):
    return _create_short_url(request.url)


# 2. Redirect to original URL
@app.get("/{short_code}")
def get_url(short_code: str):
    if short_code not in urls:
        raise HTTPException(status_code=404, detail="URL not found")

    urls[short_code]["visits"] += 1

    return RedirectResponse(url=urls[short_code]["url"])


# 3. Get visit count
@app.get("/visits/{short_code}")
def get_visits(short_code: str):
    if short_code not in urls:
        raise HTTPException(status_code=404, detail="URL not found")

    return {"short_code": short_code, "visits": urls[short_code]["visits"]}


# --- MCP tools (same in-memory store as the HTTP endpoints above) ---
# NOTE: like the HTTP API in this demo, /mcp has no auth. FastAPI
# dependencies do not run for MCP tools, so don't expose write/auth
# endpoints as tools without adding MCP auth (app.mcp(auth=...)).


@mcp.tool
def create_short_url(url: str) -> dict:
    """Create a short URL for a target URL and return its short code."""
    return _create_short_url(url)


@mcp.tool
def resolve_short_url(short_code: str) -> dict:
    """Resolve a short code to its original URL. Counts as a visit, like
    opening the short URL over HTTP (GET /{short_code})."""
    entry = urls.get(short_code)
    if entry is None:
        raise ValueError("URL not found")
    entry["visits"] += 1
    return {"short_code": short_code, "url": entry["url"], "visits": entry["visits"]}


@mcp.tool
def get_short_url_visits(short_code: str) -> dict:
    """Get the visit count for a short code."""
    entry = urls.get(short_code)
    if entry is None:
        raise ValueError("URL not found")
    return {"short_code": short_code, "visits": entry["visits"]}
