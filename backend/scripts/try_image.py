# Prueba el núcleo de IA con una imagen local.

# Uso (desde /backend): python -m scripts.try_image data/samples/recibo1.jpg

from dataclasses import asdict
import json
from pathlib import Path
import sys

# Uso (desde /backend): python -m scripts.try_image data/samples/recibo1.jpg
from app.ai import process_receipt

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python -m scripts.try_image <ruta_imagen>")
    result = process_receipt(Path(sys.argv[1]).read_bytes())
    print(json.dumps(asdict(result), indent=2, ensure_ascii=False))