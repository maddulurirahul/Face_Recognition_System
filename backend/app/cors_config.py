import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

DEVELOPMENT_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

ALLOWED_METHODS = ["GET", "POST", "PATCH"]
ALLOWED_HEADERS = ["Authorization", "Content-Type"]


def _is_valid_origin(origin: str, *, require_https: bool = False) -> bool:
    if origin == "*" or origin.strip() != origin:
        return False

    try:
        parsed = urlsplit(origin)
        parsed.port
    except ValueError:
        return False

    return bool(
        parsed.scheme in ({"https"} if require_https else {"http", "https"})
        and parsed.hostname
        and parsed.username is None
        and parsed.password is None
        and not parsed.query
        and not parsed.fragment
        and not parsed.path
    )


def get_cors_settings() -> tuple[list[str], list[str], list[str], bool]:
    environment = os.getenv("ENVIRONMENT", "development").strip().lower()

    if environment == "production":
        raw_origins = os.getenv("CORS_ALLOWED_ORIGINS", "").strip()
        if not raw_origins:
            raise RuntimeError(
                "CORS_ALLOWED_ORIGINS is required in production."
            )

        origins = [origin.strip() for origin in raw_origins.split(",")]
        if not origins or any(
            not _is_valid_origin(origin, require_https=True)
            for origin in origins
        ):
            raise RuntimeError(
                "CORS_ALLOWED_ORIGINS contains an invalid production origin."
            )

        return origins, ALLOWED_METHODS, ALLOWED_HEADERS, False

    if environment not in {"development", "test"}:
        raise RuntimeError(
            "ENVIRONMENT must be development, test, or production."
        )

    return (
        DEVELOPMENT_ORIGINS,
        ALLOWED_METHODS,
        ALLOWED_HEADERS,
        False,
    )


def validate_production_startup() -> None:
    environment = os.getenv("ENVIRONMENT", "development").strip().lower()
    if environment != "production":
        return

    required = (
        ("JWT_SECRET_KEY", "JWT secret"),
        ("REDIS_URL", "Redis connection"),
        ("DATABASE_URL", "production database URL"),
        ("BIOMETRIC_ENCRYPTION_KEY", "biometric encryption key"),
        ("CORS_ALLOWED_ORIGINS", "allowed CORS origins"),
    )
    missing = [
        label
        for variable, label in required
        if not os.getenv(variable, "").strip()
    ]
    if missing:
        raise RuntimeError(
            "Production startup is missing required configuration: "
            + ", ".join(missing)
        )
