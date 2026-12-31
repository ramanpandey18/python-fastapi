import asyncio
import time

from fastapi import FastAPI, Request

app = FastAPI()


@app.middleware("http")
async def log_request_time(request: Request, call_next):

    # Before endpoint execution
    start_time = time.perf_counter()

    print(f"Request started: {request.method} {request.url.path}")

    # Pass request to the endpoint
    response = await call_next(request)

    # After endpoint execution
    process_time = time.perf_counter() - start_time

    print(f"Request completed in {process_time:.4f} seconds")

    response.headers["X-Process-Time"] = str(process_time)

    return response


@app.get("/users")
async def get_users():
    # time.sleep(1)
    await asyncio.sleep(1)
    return {"users": ["Alice", "Bob", "Charlie"]}


@app.get("/products")
async def get_products():
    return {"products": ["Laptop", "Mobile"]}



# for nested mw
# @app.middleware("http")
# async def first(request, call_next):
#     print("A")
#     response = await call_next(request)
#     print("B")
#     return response
# 
# 
# @app.middleware("http")
# async def second(request, call_next):
#     print("C")
#     response = await call_next(request)
#     print("D")
#     return response
# 
# 
# @app.middleware("http")
# async def third(request, call_next):
#     print("E")
#     response = await call_next(request)
#     print("F")
#     return response
# 
# 
# @app.get("/")
# async def home():
#     print("Endpoint")
#     return {"message": "Hello"}
