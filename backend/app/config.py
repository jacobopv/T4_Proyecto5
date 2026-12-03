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

# --- Núcleo de IA (commit 2) ------------------------------------------------
from pathlib import Path  # noqa: E402
# Motor por defecto: EasyOCR (español/inglés, reconoce tildes y Ñ). "rapidocr" queda como respaldo liviano.
OCR_ENGINE = os.getenv("OCR_ENGINE", "easyocr").lower()
MODEL_DIR = Path(os.getenv("MODEL_DIR", "model_cache"))
MAX_IMAGE_SIDE = int(os.getenv("MAX_IMAGE_SIDE", "1280"))   # px; limita el costo en CPU
MIN_IMAGE_SIDE = int(os.getenv("MIN_IMAGE_SIDE", "900"))    # px; amplía imágenes muy pequeñas
ORIENTATION_RETRY_BELOW = float(os.getenv("ORIENTATION_RETRY_BELOW", "0.6"))  # confianza media