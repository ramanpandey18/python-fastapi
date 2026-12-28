import time

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware

app = FastAPI()

# Configuration
MAX_REQUESTS = 5
WINDOW_SECONDS = 60

# In-memory storage
requests_store = {}


class RateLimitResponse(BaseModel):
    client_ip: str
    requests_remaining: int
    message: str


# Rate limiter middleware
class RateLimiterMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):

        client_ip = request.client.host
        current_time = time.time()

        if client_ip not in requests_store:
            requests_store[client_ip] = {
                "count": 1,
                "start_time": current_time,
            }
        else:
            data = requests_store[client_ip]

            # Reset window after 60 seconds
            if current_time - data["start_time"] >= WINDOW_SECONDS:
                data["count"] = 1
                data["start_time"] = current_time

            else:
                if data["count"] >= MAX_REQUESTS:
                    raise HTTPException(
                        status_code=429,
                        detail="Too many requests. Try again later.",
                    )

                data["count"] += 1

        response = await call_next(request)
        return response


app.add_middleware(RateLimiterMiddleware)


# 1. Check rate limit
@app.get("/check")
def check_rate_limit(request: Request):
    client_ip = request.client.host
    data = requests_store.get(client_ip, {"count": 0})

    return {
        "client_ip": client_ip,
        "requests_used": data["count"],
        "requests_remaining": max(0, MAX_REQUESTS - data["count"]),
    }


# 2. Reset rate limit
@app.post("/reset")
def reset_rate_limit(request: Request):
    client_ip = request.client.host

    requests_store.pop(client_ip, None)

    return {"message": "Rate limit reset successfully"}


# 3. Get rate limit configuration
@app.get("/config")
def get_config():
    return {
        "max_requests": MAX_REQUESTS,
        "window_seconds": WINDOW_SECONDS,
    }
