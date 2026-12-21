"""Configuration classes, one per environment.

create_app() picks one of these by name ("development", "testing",
"production"). If no name is given it reads the APP_ENV environment variable.

If APP_ENV is missing too, the app starts in PRODUCTION mode. A deployment that
forgets the variable then fails safely instead of running with the development
shortcuts (debug mode, the development secret key) switched on.
"""
import os
from pathlib import Path

from dotenv import dotenv_values

# Only for local development. It is public on purpose: create_app() refuses to start in production with it.
DEV_SECRET_KEY = "dev-only-change-me-this-key-is-public"  # nosec B105


def _database_url(default=None):
    url = os.environ.get("DATABASE_URL", default)
    # Managed database URLs omit the driver. Use the Psycopg 3 driver we install.
    if url and url.startswith(("postgres://", "postgresql://")):
        return f"postgresql+psycopg://{url.split('://', 1)[1]}"
    return url


class BaseConfig:
    ADMIN_REGISTRATION_PASSWORD = os.environ.get("ADMIN_REGISTRATION_PASSWORD")
    # Signs the login tokens (JWT, HS256). Anyone who knows it can log in as anyone.
    SECRET_KEY = os.environ.get("SECRET_KEY", DEV_SECRET_KEY)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Schema changes are managed by Alembic migrations; only tests auto-create tables.
    AUTO_CREATE_TABLES = False
    SEED_DEMO_ROOMS = os.environ.get("SEED_DEMO_ROOMS", "false").lower() == "true"

    # Rooms can be used between these hours. Free slots are computed inside this window.
    OPENING_HOUR = int(os.environ.get("OPENING_HOUR", 8))
    CLOSING_HOUR = int(os.environ.get("CLOSING_HOUR", 20))

    # Login (Part B). A token stops working after this many minutes; the user logs in again.
    JWT_ACCESS_MINUTES = int(os.environ.get("JWT_ACCESS_MINUTES", 60))
    # Brute-force protection: this many wrong passwords in a row lock the account for LOCKOUT_MINUTES.
    MAX_FAILED_LOGINS = int(os.environ.get("MAX_FAILED_LOGINS", 5))
    LOCKOUT_MINUTES = int(os.environ.get("LOCKOUT_MINUTES", 15))
    # Per-IP limits as "attempts/seconds" (app/auth/rate_limit.py). These stop one IP
    # from trying passwords across many accounts or creating accounts in bulk.
    RATE_LIMIT_ENABLED = True
    RATE_LIMITS = {
        "login": os.environ.get("RATE_LIMIT_LOGIN", "10/60"),
        "register": os.environ.get("RATE_LIMIT_REGISTER", "5/3600"),
        "password": os.environ.get("RATE_LIMIT_PASSWORD", "5/900"),
    }
    # Shared with the frontend server, which sends the visitor's IP in X-Client-IP.
    # Unset: the header is ignored and every caller is counted by its connection IP.
    FLASK_PROXY_SECRET = os.environ.get("FLASK_PROXY_SECRET") or None
    # How many proxies in front of the app add to X-Forwarded-For (Render: 1). 0 = use the connection IP.
    TRUSTED_PROXY_HOPS = int(os.environ.get("TRUSTED_PROXY_HOPS", 0))

    SWAGGER = {
        "title": "University Room Management API",
        "uiversion": 3,
        "specs_route": "/docs/",
        "securityDefinitions": {
            "Bearer": {
                "type": "apiKey",
                "in": "header",
                "name": "Authorization",
                "description": "Log in with POST /api/v1/auth/login, then type: Bearer <access_token>",
            }
        },
    }


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    # Read this setting alone so local Flask never inherits Compose's database host.
    if BaseConfig.ADMIN_REGISTRATION_PASSWORD is None:
        ADMIN_REGISTRATION_PASSWORD = dotenv_values(
            Path(__file__).resolve().parents[2] / ".env", interpolate=False,
        ).get("ADMIN_REGISTRATION_PASSWORD")
    SEED_DEMO_ROOMS = os.environ.get("SEED_DEMO_ROOMS", "true").lower() == "true"
    SQLALCHEMY_DATABASE_URI = _database_url("sqlite:///dev.db")


class TestingConfig(BaseConfig):
    TESTING = True
    ADMIN_REGISTRATION_PASSWORD = None
    AUTO_CREATE_TABLES = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "testing-only-secret-key-at-least-32-bytes"  # nosec B105
    # Many tests log in over and over from 127.0.0.1; tests/test_rate_limit.py switches it on.
    RATE_LIMIT_ENABLED = False
    FLASK_PROXY_SECRET = None
    TRUSTED_PROXY_HOPS = 0


class ProductionConfig(BaseConfig):
    SQLALCHEMY_DATABASE_URI = _database_url()


CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(name=None):
    name = name or os.environ.get("APP_ENV", "production")
    try:
        return CONFIGS[name]
    except KeyError:
        raise ValueError(f"Unknown config '{name}'. Use one of: {', '.join(CONFIGS)}")
