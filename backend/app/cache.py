"""Small wrapper around Redis. If Redis is missing or down, memory is used instead."""
import json
import logging
import threading
import time

import redis

from .config import get_settings

log = logging.getLogger(__name__)
_memory: dict[str, tuple[float, str]] = {}
_lock = threading.Lock()
_url = get_settings().redis_url
_client = redis.Redis.from_url(_url, decode_responses=True, socket_timeout=3,
                               socket_connect_timeout=3) if _url else None


def _redis(action):
    """Run action(client). Returns (worked, value)."""
    if _client is None:
        return False, None
    try:
        return True, action(_client)
    except redis.RedisError as error:
        log.warning("Redis unavailable, using memory: %s", error)
        return False, None


def _mem_get(key):
    item = _memory.get(key)
    if item and item[0] > time.time():
        return item[1]
    _memory.pop(key, None)
    return None


def get(key: str):
    ok, raw = _redis(lambda c: c.get(key))
    if not ok:
        with _lock:
            raw = _mem_get(key)
    return json.loads(raw) if raw else None


def put(key: str, value, seconds: int) -> None:
    raw = json.dumps(value)
    ok, _ = _redis(lambda c: c.set(key, raw, ex=seconds))
    if not ok:
        with _lock:
            if len(_memory) > 5000:
                _memory.clear()
            _memory[key] = (time.time() + seconds, raw)


def delete(key: str) -> None:
    ok, _ = _redis(lambda c: c.delete(key))
    if not ok:
        with _lock:
            _memory.pop(key, None)


def acquire(key: str, seconds: int) -> bool:
    """A lock: True only for the first caller until it expires or is deleted."""
    ok, got = _redis(lambda c: c.set(key, "1", nx=True, ex=seconds))
    if ok:
        return bool(got)
    with _lock:
        if _mem_get(key):
            return False
        _memory[key] = (time.time() + seconds, "1")
        return True


def hit(key: str, seconds: int) -> int:
    """Count calls inside a time window (used for rate limits)."""
    key = f"{key}:{int(time.time() // seconds)}"

    def action(c):
        pipe = c.pipeline()
        pipe.incr(key)
        pipe.expire(key, seconds)
        return pipe.execute()[0]

    ok, count = _redis(action)
    if ok:
        return count
    with _lock:
        count = int(_mem_get(key) or 0) + 1
        _memory[key] = (time.time() + seconds, str(count))
        return count


def ping() -> bool:
    ok, _ = _redis(lambda c: c.ping())
    return ok
