# Evalúa el pipeline contra data/samples/ground_truth.json (Integrante 4).

# Uso (desde /backend): python -m scripts.evaluate
# Imprime el acierto por campo (comercio, fecha, total) sobre las imágenes de prueba.

import json
from pathlib import Path

from app.ai import process_receipt

SAMPLES = Path("data/samples")


def norm(s):
    return " ".join(str(s or "").upper().split())


if __name__ == "__main__":
    truth = json.loads((SAMPLES / "ground_truth.json").read_text(encoding="utf-8"))
    hits = {"merchant": 0, "date": 0, "total_amount": 0}
    for filename, expected in truth.items():
        got = process_receipt((SAMPLES / filename).read_bytes())
        ok = {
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