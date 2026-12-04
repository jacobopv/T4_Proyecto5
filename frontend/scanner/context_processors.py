from django.conf import settings


def app_settings(request):
    """Variables disponibles en todas las plantillas."""
    return {"ASSET_VERSION": settings.ASSET_VERSION, "APP_VERSION": settings.APP_VERSION}