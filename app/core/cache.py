import json

from app.core.rate_limiter import redis_client  # reusing the same connection

CACHE_TTL_SECONDS = 30


def make_task_list_key(user_id: int, status_filter, page: int, page_size: int) -> str:
    return f"tasks:{user_id}:{status_filter}:{page}:{page_size}"


def get_cached(key: str):
    raw = redis_client.get(key)
    if raw is None:
        return None
    return json.loads(raw)


def set_cached(key: str, value, ttl: int = CACHE_TTL_SECONDS):
    redis_client.set(key, json.dumps(value, default=str), ex=ttl)


def invalidate_user_task_cache(user_id: int):
    """Called whenever a task is created/updated/deleted, so stale list
    results don't stick around for the full TTL. Wildcard scan is fine
    here since per-user key counts stay small."""
    for key in redis_client.scan_iter(f"tasks:{user_id}:*"):
        redis_client.delete(key)
