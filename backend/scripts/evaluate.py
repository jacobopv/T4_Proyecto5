import json
from difflib import SequenceMatcher

# Evalúa el pipeline contra data/samples/ground_truth.json (Integrante 4).

# Uso (desde /backend): python -m scripts.evaluate
# Imprime el acierto por campo (comercio, fecha, total) sobre las imágenes de prueba.
import json
from difflib import SequenceMatcher
from pathlib import Path

from app.ai import process_receipt

SAMPLES = Path("data/samples")


def norm(s):
    return " ".join(str(s or "").upper().split())

def similar(a, b, threshold=0.8):
    """El OCR comete errores de letras (C leída como G); el comercio cuenta si es 80% o más parecido, o si un nombre contiene al otro."""
    a, b = norm(a), norm(b)
    shorter, longer = sorted((a, b), key=len)
    if len(shorter) >= 8 and shorter in longer:  # "DULCE TENTACION" dentro de "REPOSTERIA DULCE TENTACION"
        return True
    return SequenceMatcher(None, a, b).ratio() >= threshold

def similar(a, b, threshold=0.8):
    # El OCR comete errores de letras (C leída como G); el comercio cuenta si es 80% o más parecido.
    return SequenceMatcher(None, norm(a), norm(b)).ratio() >= threshold

if __name__ == "__main__":
    truth = json.loads((SAMPLES / "ground_truth.json").read_text(encoding="utf-8"))
    hits = {"merchant": 0, "date": 0, "total_amount": 0}
    for filename, expected in truth.items():
        got = process_receipt((SAMPLES / filename).read_bytes())
        ok = {
            "merchant": similar(got.merchant, expected["merchant"]),

            "merchant": norm(got.merchant) == norm(expected["merchant"]),

            "merchant": norm(got.merchant) == norm(expected["merchant"]),

            "date": got.date == expected["date"],
            "total_amount": got.total_amount == float(expected["total_amount"]),
        }
        for k, v in ok.items():
            hits[k] += v
        flags = " ".join(f"{k}={'OK' if v else 'FAIL'}" for k, v in ok.items())
        print(f"{filename:30s} {flags}  conf={got.confidence}")
    n = len(truth)
    print("\nAcierto:", {k: f"{v}/{n}" for k, v in hits.items()})