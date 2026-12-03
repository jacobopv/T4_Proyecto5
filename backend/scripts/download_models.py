# Calienta el motor OCR para que los modelos queden descargados/cargados en el build de Render.
# Uso (desde /backend):  python -m scripts.download_models

import numpy as np
from app.ai.ocr_engine import get_engine

if __name__ == "__main__":
    engine = get_engine()
    engine.read(np.full((200, 600, 3), 255, dtype=np.uint8))  # imagen en blanco: fuerza la carga
    print(f"Motor OCR listo: {engine.name}")