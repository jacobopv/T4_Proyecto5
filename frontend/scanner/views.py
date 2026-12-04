from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from . import api_client
from .formatting import format_cop, format_date


def _client_config() -> dict:
    """Configuración que el JavaScript lee del HTML (etiqueta json_script)."""
    return {"apiUrl": settings.API_BASE_URL}


@require_GET
def index(request):
    """Pantalla principal: cámara, botón «Digitalizar recibo» y formulario autocompletado."""
    return render(request, "scanner/index.html", {"app_config": _client_config(), "page": "scan"})


@require_GET
def report(request):
    """Reporte de gastos. Django consulta la API; si falla, el navegador reintenta por su cuenta."""
    summary, error = None, None
    try:
        summary = api_client.get_summary()
    except api_client.ApiError as exc:
        error = str(exc)

    rows = []
    if summary:
        rows = [
            {
                "id": item.get("id"),
                "merchant": item.get("merchant", ""),
                "date": format_date(item.get("date")),
                "amount": format_cop(item.get("total_amount")),
            }
            for item in summary["receipts"]
        ]
    context = {
        "app_config": _client_config(),
        "page": "report",
        "summary": summary,
        "rows": rows,
        "count": summary["count"] if summary else 0,
        "total": format_cop(summary["total_amount"]) if summary else format_cop(0),
        "error": error,
    }
    return render(request, "scanner/report.html", context)


@require_GET
def health(request):
    """Healthcheck del frontend (útil para comprobar el despliegue en Vercel)."""
    return JsonResponse(
        {
            "status": "ok",
            "service": "receipt-scanner-frontend",
            "version": settings.APP_VERSION,
            "api_base_url": settings.API_BASE_URL,
        }
    )
