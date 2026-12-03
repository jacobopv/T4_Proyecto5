import io

import numpy as np
from PIL import Image
import pytest

from app.ai import InvalidImageError, process_receipt
from app.ai.ocr_engine import OcrLine


def _png(w=800, h=1200, color=255) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(np.full((h, w, 3), color, dtype=np.uint8)).save(buf, "PNG")
    return buf.getvalue()


class FakeEngine:
    name = "fake"

    def __init__(self, texts):
        self.texts = texts

    def read(self, image):
        return [
            OcrLine(
                t,
                0.95,
                [[10, 40 * i], [400, 40 * i], [400, 40 * i + 25], [10, 40 * i + 25]],
            )
            for i, t in enumerate(self.texts)
        ]


def test_full_pipeline_with_fake_engine():
    engine = FakeEngine(
        [
            "TIENDA DON PEPE",
            "NIT 800.111.222-3",
            "FECHA 2026-11-30",
            "ARROZ 5.000",
            "LECHE 4.400",
            "TOTAL 9.400",
        ]
    )
    r = process_receipt(_png(), engine=engine)
    assert (r.merchant, r.date, r.total_amount) == ("TIENDA DON PEPE", "2026-11-30", 9400.0)
    assert r.raw_text_lines == 6 and 0.5 < r.confidence <= 1.0


def test_invalid_image_raises():
    with pytest.raises(InvalidImageError):
        process_receipt(b"esto no es una imagen", engine=FakeEngine([]))