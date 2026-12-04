from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("reporte/", views.report, name="report"),
    path("health", views.health, name="health"),
]
