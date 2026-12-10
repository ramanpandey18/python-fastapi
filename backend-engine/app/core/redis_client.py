import redis

from app.core.config import settings


redis_client = redis.Redis.from_url(
    settings.redis_url,
    decode_responses=True,
)


def get_idempotency_key(key: str) -> str:
    return f"notification:idempotency:{key}"


def check_idempotency(key: str):
    """
    Return the previously stored notification ID.

    Redis is the fast path for duplicate detection.
    PostgreSQL remains the source of truth.
    """

    redis_key = get_idempotency_key(key)

    return redis_client.get(redis_key)


def store_idempotency(
    key: str,
    notification_id: str,
):
    """
    Keep the idempotency result in Redis.

    TTL prevents Redis from growing forever.

    PostgreSQL still has a UNIQUE constraint on the same
    idempotency_key as the final correctness guarantee.
    """

    redis_key = get_idempotency_key(key)

    redis_client.set(
        redis_key,
        notification_id,
        ex=24 * 60 * 60,
    )