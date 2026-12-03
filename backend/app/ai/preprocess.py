from __future__ import annotations
import io
import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from app.config import MAX_IMAGE_SIDE, MIN_IMAGE_SIDE

class InvalidImageError(ValueError):
    """La imagen no se pudo leer o es demasiado pequeña."""

def load_image(data: bytes) -> np.ndarray:
    """Bytes (JPEG/PNG/WebP) -> array BGR, respetando la orientación EXIF del celular."""
    try:
        img = Image.open(io.BytesIO(data))
        img = ImageOps.exif_transpose(img).convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidImageError("El archivo no es una imagen válida") from exc
    
    arr = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    if min(arr.shape[:2]) < 50:
        raise InvalidImageError("La imagen es demasiado pequeña")
    return arr

def resize_for_ocr(img: np.ndarray) -> np.ndarray:
    """Limita el lado mayor (velocidad en CPU) y amplía imágenes muy pequeñas."""
    h, w = img.shape[:2]
    longest = max(h, w)
    
    if longest > MAX_IMAGE_SIDE:
        scale = MAX_IMAGE_SIDE / longest
    elif longest < MIN_IMAGE_SIDE:
        scale = MIN_IMAGE_SIDE / longest
    else:
        return img
        
    interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    return cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=interp)

def enhance(img: np.ndarray) -> np.ndarray:
    """Mejora de contraste local (CLAHE) + leve reducción de ruido. Devuelve BGR de 3 canales."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.fastNlMeansDenoising(gray, None, h=7, templateWindowSize=7, searchWindowSize=21)
    gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

def estimate_skew_angle(img: np.ndarray) -> float:
    """Estima la inclinación del texto en grados (positivo = antihorario). 0.0 si no es fiable."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    coords = cv2.findNonZero(bw)
    
    if coords is None or len(coords) < 500:
        return 0.0
        
    angle = cv2.minAreaRect(coords)[-1]
    # minAreaRect devuelve ángulos en (0, 90] (OpenCV >= 4.5) o [-90, 0) (versiones viejas)
    if angle > 45:
        angle -= 90
    elif angle < -45:
        angle += 90
    return float(angle)

def deskew(img: np.ndarray, min_angle: float = 0.7, max_angle: float = 15.0) -> np.ndarray:
    angle = estimate_skew_angle(img)
    if not (min_angle <= abs(angle) <= max_angle):
        return img
        
    h, w = img.shape[:2]
    matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    return cv2.warpAffine(
        img, matrix, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
    )

def rotate(img: np.ndarray, degrees: int) -> np.ndarray:
    """Rota 0/90/180/270 grados (sentido horario)."""
    codes = {
        90: cv2.ROTATE_90_CLOCKWISE,
        180: cv2.ROTATE_180,
        270: cv2.ROTATE_90_COUNTERCLOCKWISE,
    }
    return img if degrees % 360 == 0 else cv2.rotate(img, codes[degrees % 360])

def preprocess(data: bytes) -> np.ndarray:
    """Pipeline completo: decodificar -> redimensionar -> enderezar -> realzar."""
    img = load_image(data)
    img = resize_for_ocr(img)
    img = deskew(img)
    return enhance(img)