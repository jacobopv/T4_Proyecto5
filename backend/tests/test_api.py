import io

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.ai.pipeline import ExtractionResult
from app.config import ALLOWED_ORIGINS
from app.main import app
from app.services.extraction import ExtractionError

# Sin "with": no se ejecuta el arranque (precarga del modelo OCR)
client = TestClient(app)

EXTRACT = "/api/v1/receipts/extract"
RECEIPTS = "/api/v1/receipts"
SUMMARY = "/api/v1/receipts/summary"


def _png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (120, 160), "white").save(buf, "PNG")
    return buf.getvalue()


def _upload(content=None, name="recibo.png", mime="image/png"):
    return {"file": (name, content if content is not None else _png(), mime)}


@pytest.fixture
def fake_ocr(monkeypatch):
    async def fake(data: bytes) -> ExtractionResult:
        return ExtractionResult(
            merchant="FERRETERIA CENTRAL",
            date="2026-11-30",
            total_amount=85400.0,
            raw_text_lines=14,
            confidence=0.87,
        )

    monkeypatch.setattr("app.routers.receipts.extract_receipt", fake)


# ------------------------------------------------------------------ sistema
def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_unknown_route_is_404():
    assert client.get("/api/v1/no-existe").status_code == 404


# ------------------------------------------------------------------ extract
def test_extract_ok(fake_ocr):
    r = client.post(EXTRACT, files=_upload())
    assert r.status_code == 200
    assert r.json() == {
        "merchant": "FERRETERIA CENTRAL",
        "date": "2026-11-30",
        "total_amount": 85400.0,
        "raw_text_lines": 14,
        "confidence": 0.87,
    }


def test_extract_accepts_octet_stream(fake_ocr):
    assert (
        client.post(EXTRACT, files=_upload(mime="application/octet-stream")).status_code
        == 200
    )


def test_extract_wrong_type_is_415(fake_ocr):
    r = client.post(EXTRACT, files=_upload(b"hola", "nota.txt", "text/plain"))
    assert r.status_code == 415
    assert "detail" in r.json()


def test_extract_empty_file_is_400(fake_ocr):
    r = client.post(EXTRACT, files=_upload(b""))
    assert r.status_code == 400


def test_extract_too_large_is_413(fake_ocr, monkeypatch):
    monkeypatch.setattr("app.routers.receipts.MAX_UPLOAD_BYTES", 10)
    r = client.post(EXTRACT, files=_upload(b"x" * 100))
    assert r.status_code == 413


def test_extract_without_file_is_422():
    assert client.post(EXTRACT).status_code == 422


def test_extract_corrupt_image_is_400():
    # Sin fake: usa el servicio real, que rechaza la imagen antes de cargar el OCR
    r = client.post(
        EXTRACT, files=_upload(b"esto no es una imagen", "x.jpg", "image/jpeg")
    )
    assert r.status_code == 400
    assert "imagen" in r.json()["detail"].lower()


def test_extract_internal_error_is_500(monkeypatch):
    async def boom(data: bytes):
        raise ExtractionError("No se pudo procesar la imagen")

    monkeypatch.setattr("app.routers.receipts.extract_receipt", boom)
    r = client.post(EXTRACT, files=_upload())
    assert r.status_code == 500
    assert r.json()["detail"] == "No se pudo procesar la imagen"


def test_extract_null_fields_are_allowed(monkeypatch):
    async def empty(data: bytes) -> ExtractionResult:
        return ExtractionResult(
            merchant=None,
            date=None,
            total_amount=None,
            raw_text_lines=0,
            confidence=0.1,
        )

    monkeypatch.setattr("app.routers.receipts.extract_receipt", empty)
    r = client.post(EXTRACT, files=_upload())
    assert r.status_code == 200
    assert r.json()["merchant"] is None and r.json()["total_amount"] is None


# ------------------------------------------------------------------ guardar + resumen
def test_create_receipt_returns_201():
    r = client.post(
        RECEIPTS,
        json={
            "merchant": " Ferretería Central ",
            "date": "2026-11-30",
            "total_amount": 85400,
        },
    )
    assert r.status_code == 201
    body = r.json()
    assert body["id"] == 1
    assert body["merchant"] == "Ferretería Central"
    assert body["total_amount"] == 85400.0
    assert body["created_at"]


@pytest.mark.parametrize(
    "payload",
    [
        {"date": "2026-11-30", "total_amount": 100},  # falta merchant
        {"merchant": "X", "date": "2026-11-30", "total_amount": -5},  # total negativo
        {"merchant": "X", "date": "30/11/2026", "total_amount": 100},  # fecha mal formada
        {"merchant": "X", "date": "2099-01-01", "total_amount": 100},  # fecha futura
        {"merchant": "", "date": "2026-11-30", "total_amount": 100},  # comercio vacío
    ],
)
def test_create_receipt_validation_is_422(payload):
    assert client.post(RECEIPTS, json=payload).status_code == 422


def test_summary_empty():
    r = client.get(SUMMARY)
    assert r.status_code == 200
    assert r.json() == {"count": 0, "total_amount": 0.0, "receipts": []}


def test_summary_sums_receipts_newest_first():
    client.post(
        RECEIPTS,
        json={
            "merchant": "FERRETERIA CENTRAL",
            "date": "2026-11-30",
            "total_amount": 85400,
        },
    )
    client.post(
        RECEIPTS,
        json={
            "merchant": "DROGUERIA LA ECONOMIA",
            "date": "2026-11-28",
            "total_amount": 23900,
        },
    )
    body = client.get(SUMMARY).json()
    assert body["count"] == 2
    assert body["total_amount"] == 109300.0
    assert body["receipts"][0]["merchant"] == "DROGUERIA LA ECONOMIA"


def test_full_flow_extract_then_save_then_summary(fake_ocr):
    extracted = client.post(EXTRACT, files=_upload()).json()
    saved = client.post(
        RECEIPTS,
        json={
            "merchant": extracted["merchant"],
            "date": extracted["date"],
            "total_amount": extracted["total_amount"],
        },
    )
    assert saved.status_code == 201
    assert client.get(SUMMARY).json()["total_amount"] == 85400.0


# ------------------------------------------------------------------ CORS
def test_cors_allows_configured_origin():
    origin = ALLOWED_ORIGINS[0]
    r = client.options(
        EXTRACT, headers={"Origin": origin, "Access-Control-Request-Method": "POST"}
    )
    assert r.headers.get("access-control-allow-origin") == origin


def test_cors_blocks_other_origins():
    r = client.options(
        EXTRACT,
        headers={
            "Origin": "http://sitio-malicioso.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in r.headers


# ------------------------------------------------------------------ Swagger / OpenAPI
def test_required_endpoints_are_documented():
    paths = app.openapi()["paths"]
    assert "post" in paths[EXTRACT]
    assert "post" in paths[RECEIPTS]
    assert "get" in paths[SUMMARY]


def test_every_operation_has_summary_and_description():
    for path, methods in app.openapi()["paths"].items():
        for method, op in methods.items():
            assert op.get("summary"), f"{method.upper()} {path} sin summary"
            assert op.get("description"), f"{method.upper()} {path} sin description"


def test_extract_documents_error_responses():
    responses = app.openapi()["paths"][EXTRACT]["post"]["responses"]
    for code in ("200", "400", "413", "415", "422", "500"):
        assert code in responses, f"falta documentar {code}"


def test_swagger_ui_is_served():
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200