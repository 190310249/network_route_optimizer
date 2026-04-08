"""config/urls.py"""

from django.contrib import admin
from django.urls import include, path
from django.http import JsonResponse
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

API_V1 = "api/v1/"

def health_check(request):
    return JsonResponse({"status": "ok"})

urlpatterns = [
    path("health/", health_check, name="health-check"),
    # Admin
    path("admin/", admin.site.urls),

    # API v1
    path(API_V1, include("apps.authentication.urls", namespace="auth")),
    path(API_V1, include("apps.nodes.urls", namespace="nodes")),
    path(API_V1, include("apps.edges.urls", namespace="edges")),
    path(API_V1, include("apps.routes.urls", namespace="routes")),

    # OpenAPI schema + docs
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
