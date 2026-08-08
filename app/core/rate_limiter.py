"""
Simple token-bucket rate limiter, backed by Redis so it works correctly
even if we run multiple instances of the API behind a load balancer later.

How it works:
- each user gets a "bucket" that holds up to `capacity` tokens
- every request costs 1 token
- tokens refill over time at `refill_rate` tokens/second
- if the bucket is empty, the request gets rejected with 429

I picked token bucket over a fixed window counter because it allows
short bursts (e.g. someone quickly clicking through a UI) without being
as punishing as a hard "N requests per minute" cutoff.
"""

import time

import redis

from app.core.config import settings

redis_client = redis.from_url(settings.redis_url, decode_responses=True)


def is_allowed(identifier: str) -> bool:
    key = f"rate_limit:{identifier}"
    now = time.time()

    bucket = redis_client.hgetall(key)

    if not bucket:
        tokens = settings.rate_limit_capacity - 1
        last_refill = now
    else:
        tokens = float(bucket["tokens"])
        last_refill = float(bucket["last_refill"])

        elapsed = now - last_refill
        refilled = elapsed * settings.rate_limit_refill_rate
        tokens = min(settings.rate_limit_capacity, tokens + refilled)

        if tokens < 1:
            # still store the refill progress so we don't lose it next check
            redis_client.hset(key, mapping={"tokens": tokens, "last_refill": now})
            redis_client.expire(key, 60)
            return False

        tokens -= 1
        last_refill = now

    redis_client.hset(key, mapping={"tokens": tokens, "last_refill": last_refill})
    redis_client.expire(key, 60)
    return True
