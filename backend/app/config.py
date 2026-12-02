"""Configuración centralizada leída desde variables de entorno."""
import os

APP_NAME = "API Escáner de Recibos"
APP_VERSION = "0.1.0"

_default_origins = "http://localhost:8001,http://127.0.0.1:8001"
ALLOWED_ORIGINS = [
    o.strip().rstrip("/")
    for o in os.getenv("ALLOWED_ORIGINS", _default_origins).split(",")
    if o.strip()
]
