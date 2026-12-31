import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from redis.asyncio import Redis


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Setup: connect to Redis
    app.state.redis = Redis.from_url("redis://localhost:6379", decode_responses=True)

    await app.state.redis.ping()
    print("Redis connected!")

    yield

    # Teardown: close Redis client
    await app.state.redis.aclose()
    print("Redis connection closed!")


app = FastAPI(lifespan=lifespan)


# Simulated database
products = {
    101: {"id": 101, "name": "Laptop", "price": 50000},
    102: {"id": 102, "name": "Mobile", "price": 20000},
}


@app.get("/products/{product_id}")
async def get_product(product_id: int):

    redis = app.state.redis
    cache_key = f"product:{product_id}"

    # 1. Check Redis
    cached_product = await redis.get(cache_key)

    if cached_product:
        return {"source": "cache", "product": json.loads(cached_product)}

    # 2. Cache MISS: fetch from database
    product = products.get(product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # 3. Store in Redis for 5 minutes
    await redis.set(cache_key, json.dumps(product), ex=300)

    return {"source": "database", "product": product}


@app.delete("/products/{product_id}/cache")
async def clear_product_cache(product_id: int):

    redis = app.state.redis

    await redis.delete(f"product:{product_id}")

    return {"message": "Cache cleared"}
