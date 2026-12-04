import os
from pathlib import Path  # noqa: E402

APP_NAME = "API Escáner de Recibos"
APP_VERSION = "0.3.0"

_default_origins = "http://localhost:8001,http://127.0.0.1:8001"
ALLOWED_ORIGINS = [
    o.strip().rstrip("/")
    for o in os.getenv("ALLOWED_ORIGINS", _default_origins).split(",")
    if o.strip()
]

# Motor por defecto: EasyOCR (español/inglés, reconoce tildes y Ñ). "rapidocr" queda como respaldo liviano.
OCR_ENGINE = os.getenv("OCR_ENGINE", "easyocr").lower()
MODEL_DIR = Path(os.getenv("MODEL_DIR", "model_cache"))
MAX_IMAGE_SIDE = int(os.getenv("MAX_IMAGE_SIDE", "1280"))  
MIN_IMAGE_SIDE = int(os.getenv("MIN_IMAGE_SIDE", "900"))  
ORIENTATION_RETRY_BELOW = float(os.getenv("ORIENTATION_RETRY_BELOW", "0.6"))  

# Tamaño máximo de la imagen de subida (en MB)
MAX_UPLOAD_MB = float(os.getenv("MAX_UPLOAD_MB", "8"))
MAX_UPLOAD_BYTES = int(MAX_UPLOAD_MB * 1024 * 1024)
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
# Carga el modelo OCR en segundo plano al arrancar, para que la primera foto no espere
WARMUP_ON_STARTUP = os.getenv("WARMUP_ON_STARTUP", "true").lower() in ("1", "true", "yes")

# --- Núcleo de IA (commit 2) ------------------------------------------------
from pathlib import Path  # noqa: E402
# Motor por defecto: EasyOCR (español/inglés, reconoce tildes y Ñ). "rapidocr" queda como respaldo liviano.
OCR_ENGINE = os.getenv("OCR_ENGINE", "easyocr").lower()
MODEL_DIR = Path(os.getenv("MODEL_DIR", "model_cache"))
MAX_IMAGE_SIDE = int(os.getenv("MAX_IMAGE_SIDE", "1280"))   # px; limita el costo en CPU
MIN_IMAGE_SIDE = int(os.getenv("MIN_IMAGE_SIDE", "900"))    # px; amplía imágenes muy pequeñas

ORIENTATION_RETRY_BELOW = float(os.getenv("ORIENTATION_RETRY_BELOW", "0.6"))  # confianza media

ORIENTATION_RETRY_BELOW = float(os.getenv("ORIENTATION_RETRY_BELOW", "0.6"))  # confianza media
