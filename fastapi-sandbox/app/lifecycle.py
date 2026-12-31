from contextlib import asynccontextmanager

from fastapi import FastAPI, Request


@asynccontextmanager
async def lifespan(app: FastAPI):

    # STARTUP
    print("Application starting...")
    print("Initializing database...")

    app.state.message = "Application is running"
    app.state.message = "FastAPI is ready"
    app.state.database = "Database initialized"
    app.state.req_count = 0

    try:
        yield

    finally:
        # SHUTDOWN
        print("Cleaning up resources...")
        print("Application shutting down...")
        print(f"Total requests served: {app.state.req_count}")


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def home(request: Request):
    app.state.req_count += 1
    return {"message": "Welcome to FastAPI", "req_count": request.app.state.req_count}


@app.get("/status")
async def status(request: Request):
    app.state.req_count += 1
    return {
        "message": app.state.message,
        "database": app.state.database,
        "req_count": request.app.state.req_count,
    }


@app.get("/health")
async def health(request: Request):
    request.app.state.req_count += 1
    return {"status": "healthy", "req_count": request.app.state.req_count}
