from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import ALLOWED_ORIGINS, APP_NAME, APP_VERSION

app = FastAPI(
    title=APP_NAME,
    description=(
        "Servicio que recibe la imagen de una factura o recibo y devuelve "
        "los campos clave (comercio, fecha, total) extraídos con OCR."
    ),
    version=APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class HealthResponse(BaseModel):
    status: str = Field(..., examples=["ok"])
    service: str = Field(..., examples=["receipt-scanner-api"])
    version: str = Field(..., examples=["0.1.0"])


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Sistema"],
    summary="Estado del servicio",
    description="Devuelve 'ok' si el servicio está arriba. Lo usa Render como healthcheck.",
)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="receipt-scanner-api", version=APP_VERSION)


@app.get("/", include_in_schema=False)
def root():
    return {"message": "API Escáner de Recibos. Documentación en /docs"}
