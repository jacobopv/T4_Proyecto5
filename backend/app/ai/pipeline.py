from __future__ import annotations

import logging
from dataclasses import dataclass, field

import numpy as np

from app.ai import parser
from app.ai.ocr_engine import OcrEngine, OcrLine, get_engine, group_into_rows
from app.ai.preprocess import preprocess, rotate
from app.config import ORIENTATION_RETRY_BELOW

logger = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    merchant: str | None
    date: str | None  # ISO 8601: YYYY-MM-DD
    total_amount: float | None
    raw_text_lines: int
    confidence: float  # 0..1
    lines: list[str] = field(default_factory=list)  # texto completo (útil para depurar)


def _score(ocr_lines: list[OcrLine]) -> float:
    """Calidad de una lectura: cantidad de texto confiable."""
    return sum(l.confidence * max(len(l.text.strip()), 0) for l in ocr_lines)


def _mean_conf(ocr_lines: list[OcrLine]) -> float:
    return float(np.mean([l.confidence for l in ocr_lines])) if ocr_lines else 0.0


def read_with_orientation(img: np.ndarray, engine: OcrEngine) -> list[OcrLine]:
    """Lee la imagen; si la confianza es baja prueba 90/180/270 grados y se queda con la mejor."""
    best = engine.read(img)
    if _mean_conf(best) >= ORIENTATION_RETRY_BELOW and len(best) >= 5:
        return best

    best_score = _score(best)
    for degrees in (90, 270, 180):
        candidate = engine.read(rotate(img, degrees))
        if (s := _score(candidate)) > best_score:
            best, best_score = candidate, s
            logger.info("Orientación corregida: %s°", degrees)
    return best


def process_receipt(
    image_bytes: bytes, engine: OcrEngine | None = None
) -> ExtractionResult:
    """Punto de entrada del núcleo de IA. Lanza InvalidImageError si la imagen no es válida."""

    img = preprocess(image_bytes)
    engine = engine or get_engine()

    engine = engine or get_engine()
    img = preprocess(image_bytes)
    ocr_lines = read_with_orientation(img, engine)
    rows = group_into_rows(ocr_lines)

    merchant = parser.extract_merchant(rows)
    date_f = parser.extract_date(rows)
    total = parser.extract_total(rows)

    # Confianza global: calidad del OCR ponderada por los campos que sí se encontraron
    completeness = (
        0.2 * (merchant.value is not None)
        + 0.2 * (date_f.value is not None)
        + 0.6 * (total.value is not None)
    )
    field_conf = (
        0.2 * merchant.confidence
        + 0.2 * date_f.confidence
        + 0.6 * total.confidence
    )
    confidence = round(
        min(1.0, 0.5 * _mean_conf(ocr_lines) * completeness + 0.5 * field_conf),
        2,
    )

    return ExtractionResult(
        merchant=merchant.value,
        date=date_f.value,
        total_amount=total.value,
        raw_text_lines=len(rows),
        confidence=confidence,
        lines=rows,
    )