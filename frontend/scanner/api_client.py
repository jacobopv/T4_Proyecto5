
import requests
from django.conf import settings


class ApiError(Exception):
    """Error al hablar con el backend; el mensaje es apto para mostrarlo al usuario."""


def get_summary(base_url: str | None = None, timeout: float | None = None) -> dict:
    """GET /api/v1/receipts/summary -> {"count", "total_amount", "receipts": [...]}."""
    base = (base_url or settings.API_BASE_URL).rstrip("/")
    timeout = settings.API_SERVER_TIMEOUT if timeout is None else timeout
    try:
        response = requests.get(f"{base}/api/v1/receipts/summary", timeout=timeout)
    except requests.Timeout as exc:
        raise ApiError(
            "El servidor de reconocimiento tardó en responder (puede estar despertando)."
        ) from exc
    except requests.RequestException as exc:
        raise ApiError("No se pudo conectar con el servidor de reconocimiento.") from exc

    if response.status_code != 200:
        raise ApiError(f"El servidor respondió con el código {response.status_code}.")
    try:
        data = response.json()
    except ValueError as exc:
        raise ApiError("El servidor devolvió una respuesta que no es JSON.") from exc
    if not isinstance(data, dict) or not {"count", "total_amount", "receipts"} <= data.keys():
        raise ApiError("La respuesta del servidor no tiene el formato esperado.")
    return data
