import os
from pathlib import Path

os.environ.setdefault("MONTREAL_DEBUG", "0")

from .settings import *  # noqa: F403

ROOT_URLCONF = "Backend.urls_production"
MIDDLEWARE = list(MIDDLEWARE)  # noqa: F405
MIDDLEWARE.insert(2, "whitenoise.middleware.WhiteNoiseMiddleware")
WHITENOISE_ROOT = BASE_DIR / "frontend" / "build"  # noqa: F405
MEDIA_ROOT = Path(os.environ.get("MONTREAL_MEDIA_ROOT", "/data/archivos_privados"))
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_TRUSTED_ORIGINS = [
    f"https://{host}" for host in ALLOWED_HOSTS if host and "*" not in host  # noqa: F405
]
