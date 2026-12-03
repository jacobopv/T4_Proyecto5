import datetime as dt

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError


class ExtractionResponse(BaseModel):
    # Campos clave que el OCR extrajo de la imagen del recibo.

    merchant: str | None = Field(
        None, description="Nombre del comercio. `null` si no se pudo leer."
    )
    date: dt.date | None = Field(
        None,
        description="Fecha de la compra en formato AAAA-MM-DD. `null` si no se encontró.",
    )
    total_amount: float | None = Field(
        None, ge=0, description="Valor total pagado. `null` si no se encontró."
    )
    raw_text_lines: int = Field(
        ..., ge=0, description="Cantidad de líneas de texto que detectó el OCR."
    )
    confidence: float = Field(
        ..., ge=0, le=1, description="Confianza global de la extracción, de 0 a 1."
    )
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "merchant": "FERRETERIA CENTRAL",
                    "date": "2026-11-30",
                    "total_amount": 85400.0,
                    "raw_text_lines": 14,
                    "confidence": 0.87,
                }
            ]
        }
    )


class ReceiptCreate(BaseModel):
    # Recibo ya revisado y aprobado por el usuario, listo para sumar al reporte de gastos.

    merchant: str = Field(
        ..., min_length=1, max_length=120, description="Nombre del comercio."
    )
    date: dt.date = Field(..., description="Fecha de la compra en formato AAAA-MM-DD.")
    total_amount: float = Field(
        ..., gt=0, le=1_000_000_000, description="Valor total pagado (mayor que 0)."
    )
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "merchant": "FERRETERIA CENTRAL",
                    "date": "2026-11-30",
                    "total_amount": 85400.0,
                }
            ]
        },
    )

    @field_validator("date")
    @classmethod
    def date_not_in_future(cls, value: dt.date) -> dt.date:
        # se permite hoy + 1 día por la diferencia de zona horaria entre cliente y servidor
        if value > dt.date.today() + dt.timedelta(days=1):
            raise PydanticCustomError("future_date", "La fecha no puede ser futura")
        return value


class ReceiptOut(ReceiptCreate):
    # Recibo guardado, con su identificador y la hora en que se registró.

    id: int = Field(..., ge=1, description="Identificador del recibo.")
    created_at: dt.datetime = Field(
        ..., description="Fecha y hora (UTC) en que se guardó."
    )
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "merchant": "FERRETERIA CENTRAL",
                    "date": "2026-11-30",
                    "total_amount": 85400.0,
                    "id": 1,
                    "created_at": "2026-12-03T15:20:41Z",
                }
            ]
        }
    )


class SummaryResponse(BaseModel):
    # Reporte de gastos: recibos validados y monto acumulado.

    count: int = Field(..., ge=0, description="Cantidad de recibos validados.")
    total_amount: float = Field(
        ..., ge=0, description="Suma de los totales de todos los recibos."
    )
    receipts: list[ReceiptOut] = Field(
        ..., description="Recibos validados, el más reciente primero."
    )
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "count": 2,
                    "total_amount": 109300.0,
                    "receipts": [
                        {
                            "id": 2,
                            "merchant": "DROGUERIA LA ECONOMIA",
                            "date": "2026-11-28",
                            "total_amount": 23900.0,
                            "created_at": "2026-12-03T15:25:10Z",
                        },
                        {
                            "id": 1,
                            "merchant": "FERRETERIA CENTRAL",
                            "date": "2026-11-30",
                            "total_amount": 85400.0,
                            "created_at": "2026-12-03T15:20:41Z",
                        },
                    ],
                }
            ]
        }
    )


class ErrorResponse(BaseModel):
    #Formato de los errores HTTP (400, 413, 415, 500).

    detail: str = Field(..., description="Explicación del error.")
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"detail": "El archivo no es una imagen válida"}]
        }
    )