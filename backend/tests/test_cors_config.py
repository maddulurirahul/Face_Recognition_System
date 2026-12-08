import asyncio
import os
import unittest
from unittest.mock import patch

from starlette.middleware.cors import CORSMiddleware

from app.cors_config import (
    ALLOWED_HEADERS,
    ALLOWED_METHODS,
    DEVELOPMENT_ORIGINS,
    get_cors_settings,
    validate_production_startup,
)


async def call_cors_middleware(origin, method="POST"):
    with patch.dict(
        os.environ,
        {
            "ENVIRONMENT": "production",
            "CORS_ALLOWED_ORIGINS": "https://facelog.example.invalid",
        },
        clear=False,
    ):
        origins, methods, headers, credentials = get_cors_settings()

    sent = []

    async def app(_scope, _receive, send):
        await send({"type": "http.response.start", "status": 204, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    middleware = CORSMiddleware(
        app,
        allow_origins=origins,
        allow_methods=methods,
        allow_headers=headers,
        allow_credentials=credentials,
    )
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "OPTIONS",
        "scheme": "https",
        "path": "/api/auth/login",
        "raw_path": b"/api/auth/login",
        "query_string": b"",
        "headers": [
            (b"origin", origin.encode()),
            (b"access-control-request-method", method.encode()),
            (b"access-control-request-headers", b"authorization,content-type"),
        ],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 443),
    }

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    await middleware(scope, receive, send)
    response = next(item for item in sent if item["type"] == "http.response.start")
    return response["status"], {
        key.decode().lower(): value.decode()
        for key, value in response["headers"]
    }


class CorsConfigTests(unittest.TestCase):
    def test_development_preserves_local_origins(self):
        with patch.dict(
            os.environ,
            {"ENVIRONMENT": "development"},
            clear=False,
        ):
            os.environ.pop("CORS_ALLOWED_ORIGINS", None)
            origins, methods, headers, credentials = get_cors_settings()

        self.assertEqual(origins, DEVELOPMENT_ORIGINS)
        self.assertEqual(methods, ALLOWED_METHODS)
        self.assertEqual(headers, ALLOWED_HEADERS)
        self.assertFalse(credentials)

    def test_production_accepts_exact_allowed_origin(self):
        with patch.dict(
            os.environ,
            {
                "ENVIRONMENT": "production",
                "CORS_ALLOWED_ORIGINS": "https://facelog.example.invalid",
            },
            clear=False,
        ):
            origins, methods, headers, credentials = get_cors_settings()

        self.assertEqual(origins, ["https://facelog.example.invalid"])
        self.assertIn("GET", methods)
        self.assertIn("POST", methods)
        self.assertIn("PATCH", methods)
        self.assertNotIn("DELETE", methods)
        self.assertIn("Authorization", headers)
        self.assertIn("Content-Type", headers)
        self.assertNotIn("X-Forwarded-For", headers)
        self.assertFalse(credentials)
        self.assertNotIn("https://other.example.invalid", origins)

    def test_cors_middleware_allows_exact_configured_origin(self):
        status_code, headers = asyncio.run(
            call_cors_middleware("https://facelog.example.invalid")
        )

        self.assertEqual(status_code, 200)
        self.assertEqual(
            headers["access-control-allow-origin"],
            "https://facelog.example.invalid",
        )
        self.assertNotIn("access-control-allow-credentials", headers)

    def test_cors_middleware_rejects_unconfigured_origin(self):
        _status_code, headers = asyncio.run(
            call_cors_middleware("https://other.example.invalid")
        )

        self.assertNotIn("access-control-allow-origin", headers)

    def test_cors_preflight_limits_methods_and_headers(self):
        _status_code, headers = asyncio.run(
            call_cors_middleware("https://facelog.example.invalid")
        )

        self.assertEqual(
            headers["access-control-allow-methods"],
            "GET, POST, PATCH",
        )
        self.assertIn("authorization", headers["access-control-allow-headers"].lower())
        self.assertIn("content-type", headers["access-control-allow-headers"].lower())
        self.assertNotIn("delete", headers["access-control-allow-methods"].lower())

    def test_production_rejects_missing_origins(self):
        with patch.dict(
            os.environ,
            {"ENVIRONMENT": "production"},
            clear=False,
        ):
            os.environ.pop("CORS_ALLOWED_ORIGINS", None)
            with self.assertRaises(RuntimeError):
                get_cors_settings()

    def test_production_rejects_wildcard_origin(self):
        with patch.dict(
            os.environ,
            {
                "ENVIRONMENT": "production",
                "CORS_ALLOWED_ORIGINS": "*",
            },
            clear=False,
        ):
            with self.assertRaises(RuntimeError):
                get_cors_settings()

    def test_production_rejects_malformed_origin(self):
        with patch.dict(
            os.environ,
            {
                "ENVIRONMENT": "production",
                "CORS_ALLOWED_ORIGINS": "facelog.example.invalid",
            },
            clear=False,
        ):
            with self.assertRaises(RuntimeError):
                get_cors_settings()

    def test_production_rejects_http_origin(self):
        with patch.dict(
            os.environ,
            {
                "ENVIRONMENT": "production",
                "CORS_ALLOWED_ORIGINS": "http://facelog.example.invalid",
            },
            clear=False,
        ):
            with self.assertRaises(RuntimeError):
                get_cors_settings()

    def test_production_rejects_origin_with_path_or_credentials(self):
        for origin in (
            "https://facelog.example.invalid/app",
            "https://user@facelog.example.invalid",
            "https://facelog.example.invalid:invalid",
        ):
            with self.subTest(origin_category=origin.split("/")[2]):
                with patch.dict(
                    os.environ,
                    {
                        "ENVIRONMENT": "production",
                        "CORS_ALLOWED_ORIGINS": origin,
                    },
                    clear=False,
                ):
                    with self.assertRaises(RuntimeError):
                        get_cors_settings()

    def test_invalid_environment_fails_closed(self):
        with patch.dict(
            os.environ,
            {"ENVIRONMENT": "staging"},
            clear=False,
        ):
            with self.assertRaises(RuntimeError):
                get_cors_settings()

    def test_production_requires_all_external_configuration(self):
        required = {
            "ENVIRONMENT": "production",
            "JWT_SECRET_KEY": "x" * 32,
            "REDIS_URL": "redis://127.0.0.1:6379/0",
            "DATABASE_URL": "sqlite:///synthetic-production.db",
            "BIOMETRIC_ENCRYPTION_KEY": "synthetic-key-placeholder",
            "CORS_ALLOWED_ORIGINS": "https://facelog.example.invalid",
        }
        with patch.dict(os.environ, required, clear=True):
            validate_production_startup()

    def test_production_rejects_missing_required_configuration(self):
        with patch.dict(
            os.environ,
            {"ENVIRONMENT": "production"},
            clear=True,
        ):
            with self.assertRaises(RuntimeError):
                validate_production_startup()


if __name__ == "__main__":
    unittest.main()
