"""
config/settings/development.py
Development-only settings — never deploy these to production.
"""

from .base import *  # noqa: F401, F403
from .base import env, INSTALLED_APPS, MIDDLEWARE

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Show DRF browsable API in development
REST_FRAMEWORK = {  # type: ignore[assignment]
    **globals().get("REST_FRAMEWORK", {}),
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
}

# Relax rate limits locally so they don't interfere with development
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {  # type: ignore[index]
    "anon": "1000/minute",
    "user": "1000/minute",
    "login": "100/minute",
    "register": "100/minute",
    "route_query": "1000/minute",
}

# Simple SQLite for local dev (override DATABASE_URL in .env for Postgres)
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "dev.sqlite3",  # noqa: F405
        "ATOMIC_REQUESTS": True,
    }
}

# Dummy cache for local dev (no Redis needed)
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    }
}

CORS_ALLOW_ALL_ORIGINS = True
