import hashlib
import os
from functools import lru_cache

from redis import Redis
from redis.exceptions import RedisError


FAILED_LOGIN_LIMIT = 5
FAILED_LOGIN_WINDOW_SECONDS = 15 * 60

_INCREMENT_FAILURE_SCRIPT = """
local count = redis.call("INCR", KEYS[1])
if count == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end
return count
"""


class LoginRateLimitExceeded(Exception):
    def __init__(self, retry_after_seconds: int):
        self.retry_after_seconds = retry_after_seconds


class LoginRateLimitUnavailable(Exception):
    pass


def _counter_key(client_ip: str) -> str:
    ip_digest = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()
    return f"facelog:login:failures:{ip_digest}"


@lru_cache(maxsize=1)
def _redis_client() -> Redis:
    redis_url = os.getenv("REDIS_URL")
    if not redis_url:
        raise LoginRateLimitUnavailable

    try:
        return Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
    except (RedisError, ValueError) as exc:
        raise LoginRateLimitUnavailable from exc


def _retry_after(client: Redis, key: str) -> int:
    try:
        ttl = int(client.ttl(key))
    except (RedisError, TypeError, ValueError) as exc:
        raise LoginRateLimitUnavailable from exc

    return ttl if ttl > 0 else FAILED_LOGIN_WINDOW_SECONDS


def ensure_login_allowed(client_ip: str) -> None:
    client = _redis_client()
    try:
        count = int(client.get(_counter_key(client_ip)) or 0)
    except (RedisError, TypeError, ValueError) as exc:
        raise LoginRateLimitUnavailable from exc

    if count >= FAILED_LOGIN_LIMIT:
        raise LoginRateLimitExceeded(
            _retry_after(client, _counter_key(client_ip))
        )


def record_failed_login(client_ip: str) -> None:
    client = _redis_client()
    key = _counter_key(client_ip)
    try:
        count = int(
            client.eval(
                _INCREMENT_FAILURE_SCRIPT,
                1,
                key,
                FAILED_LOGIN_WINDOW_SECONDS,
            )
        )
    except (RedisError, TypeError, ValueError) as exc:
        raise LoginRateLimitUnavailable from exc

    if count > FAILED_LOGIN_LIMIT:
        raise LoginRateLimitExceeded(_retry_after(client, key))


def clear_failed_logins(client_ip: str) -> None:
    client = _redis_client()
    try:
        client.delete(_counter_key(client_ip))
    except RedisError as exc:
        raise LoginRateLimitUnavailable from exc
