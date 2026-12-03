

from __future__ import annotations
import logging
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol
import numpy as np
from app.config import MODEL_DIR, OCR_ENGINE

logger = logging.getLogger(__name__)

@dataclass
class OcrLine:
    # Un fragmento de texto detectado por el OCR.
    text: str
    confidence: float  # 0..1
    box: list[list[float]]  # 4 puntos [[x, y], ...]

    @property
    def y_center(self) -> float:
        return float(np.mean([p[1] for p in self.box]))

    @property
    def x_left(self) -> float:
        return float(min(p[0] for p in self.box))

    @property
    def height(self) -> float:
        ys = [p[1] for p in self.box]
        return float(max(ys) - min(ys))

class OcrEngine(Protocol):
    name: str
    def read(self, image_bgr: np.ndarray) -> list[OcrLine]: ...

class RapidOcrEngine:
    name = "rapidocr"

    def __init__(self) -> None:
        from rapidocr_onnxruntime import RapidOCR  # import perezoso
        # use_cls=True activa el clasificador de ángulo (texto girado 180°)
        self._ocr = RapidOCR()

    def read(self, image_bgr: np.ndarray) -> list[OcrLine]:
        result, _ = self._ocr(image_bgr, use_cls=True)
        lines: list[OcrLine] = []
        for box, text, score in result or []:
            lines.append(OcrLine(text=str(text), confidence=float(score), box=box))
        return lines

class EasyOcrEngine:
    name = "easyocr"

    def __init__(self) -> None:
        import easyocr  # import perezoso
        import torch
        torch.set_num_threads(1)  # menos RAM y comportamiento estable en el plan gratuito
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        self._reader = easyocr.Reader(
            ["es", "en"],
            gpu=False,
            model_storage_directory=str(MODEL_DIR),
            user_network_directory=str(MODEL_DIR / "user_network"),
            quantize=True,  # cuantiza el reconocedor: ahorra memoria
            verbose=False,
        )

    def read(self, image_bgr: np.ndarray) -> list[OcrLine]:
        lines: list[OcrLine] = []
        for box, text, conf in self._reader.readtext(image_bgr, paragraph=False):
            lines.append(OcrLine(text=str(text), confidence=float(conf), box=[list(map(float, p)) for p in box]))
        return lines

@lru_cache(maxsize=1)
def get_engine() -> OcrEngine:
    # Devuelve el motor configurado (se instancia una sola vez).
    logger.info("Cargando motor OCR: %s", OCR_ENGINE)
    if OCR_ENGINE == "easyocr":
        return EasyOcrEngine()
    if OCR_ENGINE == "rapidocr":
        return RapidOcrEngine()
    raise ValueError(f"OCR_ENGINE no soportado: {OCR_ENGINE!r} (use 'rapidocr' o 'easyocr')")

def group_into_rows(lines: list[OcrLine]) -> list[str]:
    # Une fragmentos que están en la misma fila visual y los ordena de arriba a abajo.
    # En una tirilla, "TOTAL" y "85.400" suelen salir como dos detecciones separadas; el parser
    # necesita verlas en una sola línea de texto: "TOTAL 85.400".
    
    if not lines:
        return []
        
    ordered = sorted(lines, key=lambda l: l.y_center)
    median_h = float(np.median([max(l.height, 1.0) for l in ordered]))
    tolerance = 0.6 * median_h
    rows: list[list[OcrLine]] = []
    
    for line in ordered:
        if rows and abs(line.y_center - np.mean([l.y_center for l in rows[-1]])) <= tolerance:
            rows[-1].append(line)
        else:
            rows.append([line])
            
    return [
        " ".join(l.text.strip() for l in sorted(row, key=lambda l: l.x_left) if l.text.strip())
        for row in rows
    ]