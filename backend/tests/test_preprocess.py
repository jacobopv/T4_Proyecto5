import io
import numpy as np
import pytest
from PIL import Image
from app.ai.preprocess import InvalidImageError, estimate_skew_angle, load_image, preprocess, rotate

def _png(w=500, h=700) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(np.full((h, w, 3), 255, dtype=np.uint8)).save(buf, "PNG")
    return buf.getvalue()

def test_preprocess_returns_bgr_3_channels():
    out = preprocess(_png())
    assert out.ndim == 3 and out.shape[2] == 3

def test_invalid_bytes_raise():
    with pytest.raises(InvalidImageError):
        load_image(b"esto no es una imagen")

def test_rotate_swaps_dimensions():
    img = np.zeros((100, 50, 3), dtype=np.uint8)
    assert rotate(img, 90).shape[:2] == (50, 100)
    assert rotate(img, 180).shape[:2] == (100, 50)

def test_blank_image_has_no_skew():
    assert estimate_skew_angle(np.full((300, 300, 3), 255, dtype=np.uint8)) == 0.0