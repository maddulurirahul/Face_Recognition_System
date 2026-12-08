import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi import HTTPException
from redis.exceptions import RedisError
from starlette.requests import Request

from app.routes.auth_routes import login
from app.services import auth_rate_limit
from app.services.auth_rate_limit import (
    FAILED_LOGIN_LIMIT,
    FAILED_LOGIN_WINDOW_SECONDS,
    LoginRateLimitExceeded,
    LoginRateLimitUnavailable,
    clear_failed_logins,
    ensure_login_allowed,
    record_failed_login,
)


class FakeRedis:
    def __init__(self):
        self.values = {}
        self.ttls = {}

    def get(self, key):
        return self.values.get(key)

    def eval(self, _script, _key_count, key, window_seconds):
        current = int(self.values.get(key, 0)) + 1
        self.values[key] = str(current)
        if current == 1:
            self.ttls[key] = int(window_seconds)
        return current

    def ttl(self, key):
        return self.ttls.get(key, -2)

    def delete(self, key):
        self.values.pop(key, None)
        self.ttls.pop(key, None)


def make_request(client_ip):
    return Request(
        {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/auth/login",
            "raw_path": b"/api/auth/login",
            "query_string": b"",
            "headers": [],
            "client": (client_ip, 12345),
            "server": ("testserver", 80),
        }
    )


class AuthRateLimitTests(unittest.TestCase):
    def setUp(self):
        self.redis = FakeRedis()
        self.redis_client_impl = auth_rate_limit._redis_client
        self.redis_patch = patch(
            "app.services.auth_rate_limit._redis_client",
            return_value=self.redis,
        )
        self.redis_patch.start()
        self.addCleanup(self.redis_patch.stop)

    def test_failed_attempts_block_ip_until_window_expires(self):
        client_ip = "203.0.113.25"
        for _ in range(FAILED_LOGIN_LIMIT):
            record_failed_login(client_ip)

        with self.assertRaises(LoginRateLimitExceeded) as blocked:
            ensure_login_allowed(client_ip)

        self.assertEqual(
            blocked.exception.retry_after_seconds,
            FAILED_LOGIN_WINDOW_SECONDS,
        )

        clear_failed_logins(client_ip)
        ensure_login_allowed(client_ip)

    def test_concurrent_excess_failure_is_rejected(self):
        client_ip = "203.0.113.26"
        for _ in range(FAILED_LOGIN_LIMIT):
            record_failed_login(client_ip)

        with self.assertRaises(LoginRateLimitExceeded):
            record_failed_login(client_ip)

    def test_failed_attempt_counters_are_scoped_by_client_ip(self):
        for _ in range(FAILED_LOGIN_LIMIT):
            record_failed_login("203.0.113.31")

        ensure_login_allowed("203.0.113.32")
        with self.assertRaises(LoginRateLimitExceeded):
            ensure_login_allowed("203.0.113.31")

    def test_redis_failure_fails_closed(self):
        self.redis.get = Mock(side_effect=RedisError("unavailable"))

        with self.assertRaises(LoginRateLimitUnavailable):
            ensure_login_allowed("203.0.113.27")

    def test_missing_redis_configuration_fails_closed(self):
        self.redis_client_impl.cache_clear()
        self.addCleanup(self.redis_client_impl.cache_clear)
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(LoginRateLimitUnavailable):
                self.redis_client_impl()

    def test_redis_client_configures_connection_timeouts(self):
        self.redis_client_impl.cache_clear()
        with patch.dict(
            os.environ,
            {"REDIS_URL": "redis://127.0.0.1:6379/0"},
            clear=False,
        ):
            with patch(
                "app.services.auth_rate_limit.Redis.from_url",
            ) as from_url:
                self.redis_client_impl()

        kwargs = from_url.call_args.kwargs
        self.assertEqual(kwargs["socket_connect_timeout"], 2)
        self.assertEqual(kwargs["socket_timeout"], 2)

    def test_login_returns_429_when_ip_is_blocked(self):
        with patch(
            "app.routes.auth_routes.ensure_login_allowed",
            side_effect=LoginRateLimitExceeded(120),
        ):
            with self.assertRaises(HTTPException) as blocked:
                login(
                    make_request("203.0.113.28"),
                    SimpleNamespace(username="synthetic", password="invalid"),
                    db=None,
                )

        self.assertEqual(blocked.exception.status_code, 429)
        self.assertEqual(blocked.exception.headers["Retry-After"], "120")

    def test_invalid_login_records_failed_attempt_for_client_ip(self):
        db = Mock()
        db.query.return_value.filter.return_value.first.return_value = None
        with (
            patch("app.routes.auth_routes.ensure_login_allowed"),
            patch("app.routes.auth_routes.record_failed_login") as record,
        ):
            with self.assertRaises(HTTPException) as invalid:
                login(
                    make_request("203.0.113.34"),
                    SimpleNamespace(username="synthetic", password="invalid"),
                    db=db,
                )

        self.assertEqual(invalid.exception.status_code, 401)
        record.assert_called_once_with("203.0.113.34")

    def test_login_returns_503_when_rate_limit_store_is_unavailable(self):
        with patch(
            "app.routes.auth_routes.ensure_login_allowed",
            side_effect=LoginRateLimitUnavailable,
        ):
            with self.assertRaises(HTTPException) as unavailable:
                login(
                    make_request("203.0.113.29"),
                    SimpleNamespace(username="synthetic", password="invalid"),
                    db=None,
                )

        self.assertEqual(unavailable.exception.status_code, 503)
        self.assertEqual(
            unavailable.exception.detail,
            "Login protection is temporarily unavailable.",
        )

    def test_successful_login_clears_client_ip_counter(self):
        admin = SimpleNamespace(
            id=42,
            is_active=True,
            hashed_password="synthetic-hash",
        )
        db = Mock()
        db.query.return_value.filter.return_value.first.return_value = admin
        with (
            patch("app.routes.auth_routes.ensure_login_allowed"),
            patch("app.routes.auth_routes.verify_password", return_value=True),
            patch("app.routes.auth_routes.clear_failed_logins") as clear,
            patch("app.routes.auth_routes.create_access_token", return_value="token"),
        ):
            response = login(
                make_request("203.0.113.30"),
                SimpleNamespace(username="synthetic", password="synthetic"),
                db=db,
            )

        self.assertEqual(response["access_token"], "token")
        clear.assert_called_once_with("203.0.113.30")


if __name__ == "__main__":
    unittest.main()
