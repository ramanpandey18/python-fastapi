import uuid

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

app = FastAPI()

# In-memory storage
urls = {}


class URLRequest(BaseModel):
    url: str


# 1. Create short URL
@app.post("/create")
def create_url(request: URLRequest):
    short_code = uuid.uuid4().hex[:6]

    urls[short_code] = {"url": request.url, "visits": 0}

    return {
        "short_code": short_code,
        "short_url": f"http://localhost:8000/{short_code}",
    }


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
