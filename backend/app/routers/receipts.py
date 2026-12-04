from fastapi import APIRouter, File, HTTPException, UploadFile

from app.ai.preprocess import InvalidImageError
from app.config import ALLOWED_IMAGE_TYPES, MAX_UPLOAD_BYTES, MAX_UPLOAD_MB
from app.schemas.receipt import (
    ErrorResponse,
    ExtractionResponse,
    ReceiptCreate,
    ReceiptOut,
    SummaryResponse,
)
from app.services.extraction import ExtractionError, extract_receipt
from app.services.store import store

router = APIRouter(prefix="/api/v1/receipts", tags=["Recibos"])


@router.post(
    "/extract",
    response_model=ExtractionResponse,
    summary="Extraer datos de un recibo",
    description=(
        "Recibe la **imagen** de una factura o tirilla (JPG, PNG o WebP) y devuelve los campos "
        "clave leídos con OCR (EasyOCR) y reglas de extracción: comercio, fecha y total.\n\n"
        "- Si el OCR no logra leer un campo, llega `null` y el usuario debe completarlo a mano.\n"
        "- `confidence` es una confianza global entre 0 y 1; valores bajos (< 0.6) indican que "
        "conviene revisar los datos.\n"
        "- **Esta operación no guarda nada.** Para sumar el recibo al reporte use `POST /api/v1/receipts`.\n"
        "- La primera petición puede tardar más (el servidor gratuito se duerme y debe cargar el modelo)."
    ),
    responses={
        400: {
            "model": ErrorResponse,
            "description": "El archivo está vacío o no es una imagen válida.",
        },
        413: {
            "model": ErrorResponse,
            "description": "La imagen supera el tamaño máximo permitido.",
        },
        415: {
            "model": ErrorResponse,
            "description": "El tipo de archivo no es una imagen (JPG, PNG o WebP).",
        },
        500: {
            "model": ErrorResponse,
            "description": "Fallo interno al procesar la imagen.",
        },
    },
)
async def extract(
    file: UploadFile = File(..., description="Imagen del recibo (JPG, PNG o WebP)."),
) -> ExtractionResponse:
    content_type = (file.content_type or "").split(";")[0].strip().lower()
    # algunos clientes envían application/octet-stream: en ese caso se valida decodificando la imagen
    if (
        content_type
        and content_type not in ALLOWED_IMAGE_TYPES
        and content_type != "application/octet-stream"
    ):
        raise HTTPException(
            status_code=415,
            detail="Formato no soportado. Use una imagen JPG, PNG o WebP.",
        )

    data = await file.read(
        MAX_UPLOAD_BYTES + 1
    )  # se lee 1 byte de más para detectar el exceso
    if not data:
        raise HTTPException(status_code=400, detail="El archivo está vacío.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"La imagen supera el tamaño máximo de {MAX_UPLOAD_MB:g} MB.",
        )

    try:
        result = await extract_receipt(data)
    except InvalidImageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ExtractionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return ExtractionResponse(
        merchant=result.merchant,
        date=result.date,
        total_amount=result.total_amount,
        raw_text_lines=result.raw_text_lines,
        confidence=result.confidence,
    )


@router.post(
    "",
    response_model=ReceiptOut,
    status_code=201,
    summary="Guardar un recibo validado",
    description=(
        "Guarda un recibo que el usuario **revisó y aprobó** (por ejemplo, después de corregir los "
        "campos que devolvió `/extract`) para sumarlo al reporte de gastos.\n\n"
        "Reglas: `merchant` no puede estar vacío, `date` debe ser AAAA-MM-DD y no futura, "
        "`total_amount` debe ser mayor que 0. Los datos se guardan en memoria."
    ),
)
def create_receipt(receipt: ReceiptCreate) -> ReceiptOut:
    return store.add(receipt)


@router.get(
    "/summary",
    response_model=SummaryResponse,
    summary="Resumen de gastos",
    description=(
        "Devuelve el listado de recibos validados (el más reciente primero) y el **monto total "
        "acumulado** de los gastos registrados. Si aún no hay recibos devuelve `count: 0` y total `0.0`."
    ),
)
def summary() -> SummaryResponse:
    receipts = store.get_all()
    return SummaryResponse(
        count=len(receipts), total_amount=store.total(), receipts=receipts
    )