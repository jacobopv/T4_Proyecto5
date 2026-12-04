import argparse
import json
import mimetypes
from pathlib import Path
import sys

import httpx


def show(title: str, response: httpx.Response) -> None:
    print(f"\n== {title}  [HTTP {response.status_code}]")
    try:
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    except ValueError:
        print(response.text)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Prueba de extremo a extremo de la API de recibos"
    )
    parser.add_argument("image", help="ruta de la foto del recibo")
    parser.add_argument(
        "--url", default="http://localhost:8000", help="URL base de la API"
    )
    parser.add_argument(
        "--save",
        action="store_true",
        help="guardar el recibo extraído en el resumen",
    )
    args = parser.parse_args()

    path = Path(args.image)
    base = args.url.rstrip("/")
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"

    # timeout alto: la primera petición puede tardar (Render "dormido" + carga del modelo)
    with httpx.Client(timeout=180) as client:
        show("GET /health", client.get(f"{base}/health"))
        response = client.post(
            f"{base}/api/v1/receipts/extract",
            files={"file": (path.name, path.read_bytes(), mime)},
        )
        show("POST /api/v1/receipts/extract", response)
        if response.status_code != 200:
            return 1

        data = response.json()
        if args.save:
            if not (data["merchant"] and data["date"] and data["total_amount"]):
                print(
                    "\nNo se guardó: el OCR no leyó todos los campos (hay que completarlos a mano)."
                )
            else:
                payload = {k: data[k] for k in ("merchant", "date", "total_amount")}
                show(
                    "POST /api/v1/receipts",
                    client.post(f"{base}/api/v1/receipts", json=payload),
                )

        show(
            "GET /api/v1/receipts/summary",
            client.get(f"{base}/api/v1/receipts/summary"),
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())