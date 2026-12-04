import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import ALLOWED_ORIGINS, APP_NAME, APP_VERSION, WARMUP_ON_STARTUP
from app.routers import receipts
from app.services.extraction import warmup

TAGS = [
    {"name": "Recibos", "description": "Extracción con OCR y reporte de gastos."},
    {"name": "Sistema", "description": "Estado del servicio."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # La carga del modelo corre en segundo plano: el servidor responde /health de inmediato.
    if WARMUP_ON_STARTUP:
        app.state.warmup_task = asyncio.create_task(asyncio.to_thread(warmup))
    yield


app = FastAPI(
    title=APP_NAME,
    description=(
        "Servicio que recibe la imagen de una factura o recibo y devuelve "
        "los campos clave (comercio, fecha, total) extraídos con OCR.\n\n"
        "**Flujo:** 1) `POST /api/v1/receipts/extract` con la foto → 2) el usuario revisa los datos → "
        "3) `POST /api/v1/receipts` para guardarlos → 4) `GET /api/v1/receipts/summary` para ver el total."
    ),
    version=APP_VERSION,
    openapi_tags=TAGS,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(receipts.router)


class HealthResponse(BaseModel):
    status: str = Field(..., examples=["ok"])
    service: str = Field(..., examples=["receipt-scanner-api"])
    version: str = Field(..., examples=["0.3.0"])


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Sistema"],
    summary="Estado del servicio",
    description="Devuelve 'ok' si el servicio está arriba. Lo usa Render como healthcheck.",
)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok", service="receipt-scanner-api", version=APP_VERSION
    )


@app.get("/", include_in_schema=False)
def root():
    return {"message": "API Escáner de Recibos. Documentación en /docs"}