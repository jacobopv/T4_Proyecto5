import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def env_list(name: str) -> list[str]:
    return [item.strip() for item in os.getenv(name, "").split(",") if item.strip()]


APP_VERSION = "0.4.0"
DEBUG = env_bool("DJANGO_DEBUG", False)
ON_VERCEL = bool(os.getenv("VERCEL"))

# --- Seguridad --------------------------------------------------------------
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if ON_VERCEL:
        raise ImproperlyConfigured(
            "Falta la variable de entorno DJANGO_SECRET_KEY en Vercel "
            "(Project Settings -> Environment Variables)."
        )
    SECRET_KEY = "clave-solo-para-desarrollo-local-no-usar-en-produccion"

ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    "[::1]",
    "testserver",
    ".vercel.app",
] + env_list("DJANGO_ALLOWED_HOSTS")

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"

if ON_VERCEL:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# --- Aplicación --------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "scanner",
]

# Sin sesiones, autenticación ni CSRF: no hay formularios que escriban en Django.
# El navegador habla directo con la API (fetch); Django solo sirve las páginas.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "scanner.middleware.SecurityHeadersMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "scanner.context_processors.app_settings",
            ],
        },
    }
]

# Serverless: no hay base de datos. Los recibos viven en el backend (memoria).
DATABASES: dict = {}

# --- Integración con el backend FastAPI --------------------------------------
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").strip().rstrip("/")
# Tiempo máximo que Django espera al backend al armar /reporte/ (Vercel corta a los ~10 s)
API_SERVER_TIMEOUT = float(os.getenv("API_SERVER_TIMEOUT", "8"))

# --- Idioma y zona horaria --------------------------------------------------
LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = False
USE_TZ = True

# --- Archivos estáticos (WhiteNoise los sirve sin necesidad de collectstatic) --
STATIC_URL = "/static/"
# Sin collectstatic: WhiteNoise sirve los archivos de scanner/static directamente (finders)
STATIC_ROOT = None
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = DEBUG
ASSET_VERSION = APP_VERSION

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"