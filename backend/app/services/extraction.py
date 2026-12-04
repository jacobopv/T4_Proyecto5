import logging
import threading
from starlette.concurrency import run_in_threadpool
from app.ai.ocr_engine import get_engine
from app.ai.pipeline import ExtractionResult, process_receipt
from app.ai.preprocess import InvalidImageError

logger = logging.getLogger(__name__)
_OCR_LOCK = threading.Lock()


class ExtractionError(Exception):
    """Falla inesperada del OCR (no es culpa de la imagen subida)."""


def _run(image_bytes: bytes) -> ExtractionResult:
    with _OCR_LOCK:
        return process_receipt(image_bytes)


async def extract_receipt(image_bytes: bytes) -> ExtractionResult:
    """Procesa la imagen en un hilo. Lanza InvalidImageError o ExtractionError."""
    try:
        return await run_in_threadpool(_run, image_bytes)
    except InvalidImageError:
        raise  # imagen mala: el endpoint la convierte en HTTP 400
    except Exception as exc:
        logger.exception("Fallo inesperado procesando el recibo")
        raise ExtractionError("No se pudo procesar la imagen") from exc


def warmup() -> None:
    """Carga el modelo OCR. Se llama en segundo plano al arrancar; nunca debe tumbar el servidor."""
    try:
        with _OCR_LOCK:
            get_engine()
        logger.info("Modelo OCR precargado")
    except Exception:
        logger.exception("No se pudo precargar el modelo OCR (se intentará en la primera petición)")
