from django.conf import settings
from django.shortcuts import render


def index(request):
    """Página base: muestra el estado de la conexión con el backend."""
    return render(request, "scanner/index.html", {"api_base_url": settings.API_BASE_URL})
