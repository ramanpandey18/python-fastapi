import uuid

from fastapi import FastAPI, Request

app = FastAPI()


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):

    # Generate unique ID
    request_id = str(uuid.uuid4())

    # Store ID for this request
    request.state.request_id = request_id

    print(f"[{request_id}] Request started: {request.url.path}")

    response = await call_next(request)

    # Add ID to response header
    response.headers["X-Request-ID"] = request_id

    print(f"[{request_id}] Request completed")

    return response


@app.get("/users")
async def get_users(request: Request):

    request_id = request.state.request_id

    print(f"[{request_id}] Fetching users")

    return {
        "request_id": request_id,
        "users": ["Alice", "Bob"]
    }
