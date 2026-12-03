import asyncio
import threading
import time
import pytest
from app.ai import pipeline
from app.ai.pipeline import ExtractionResult
from app.ai.preprocess import InvalidImageError
from app.services import extraction

RESULT = ExtractionResult(
    merchant="FERRETERIA CENTRAL",
    date="2026-11-30",
    total_amount=85400.0,
    raw_text_lines=14,
    confidence=0.87,
)


def test_returns_pipeline_result(monkeypatch):
    monkeypatch.setattr(extraction, "process_receipt", lambda data: RESULT)
    assert asyncio.run(extraction.extract_receipt(b"x")) is RESULT


def test_invalid_image_is_propagated(monkeypatch):
    def boom(data):
        raise InvalidImageError("El archivo no es una imagen válida")

    monkeypatch.setattr(extraction, "process_receipt", boom)
    with pytest.raises(InvalidImageError):
        asyncio.run(extraction.extract_receipt(b"x"))


def test_unexpected_error_becomes_extraction_error(monkeypatch):
    def boom(data):
        raise RuntimeError("se cayó el modelo")

    monkeypatch.setattr(extraction, "process_receipt", boom)
    with pytest.raises(extraction.ExtractionError):
        asyncio.run(extraction.extract_receipt(b"x"))


def test_ocr_runs_one_image_at_a_time(monkeypatch):
    state = {"active": 0, "peak": 0}
    guard = threading.Lock()

    def slow(data):
        with guard:
            state["active"] += 1
            state["peak"] = max(state["peak"], state["active"])
        time.sleep(0.05)
        with guard:
            state["active"] -= 1
        return RESULT

    monkeypatch.setattr(extraction, "process_receipt", slow)

    async def run_four():
        await asyncio.gather(*(extraction.extract_receipt(b"x") for _ in range(4)))

    asyncio.run(run_four())
    assert state["peak"] == 1


def test_bad_image_fails_before_loading_the_engine(monkeypatch):
    def must_not_load():
        raise AssertionError("no debe cargar el motor OCR con una imagen inválida")

    monkeypatch.setattr(pipeline, "get_engine", must_not_load)
    with pytest.raises(InvalidImageError):
        pipeline.process_receipt(b"esto no es una imagen")


def test_warmup_never_raises(monkeypatch):
    def boom():
        raise RuntimeError("sin memoria")

    monkeypatch.setattr(extraction, "get_engine", boom)
    extraction.warmup()  # no debe lanzar excepción
