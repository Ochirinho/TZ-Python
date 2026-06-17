"""Корневая маршрутизация проекта."""
from django.http import JsonResponse
from django.urls import include, path


def root(_request):
    """Короткая справка по доступным группам эндпоинтов."""
    return JsonResponse(
        {
            "service": "Custom Auth & Access Control API",
            "endpoints": {
                "auth": "/api/auth/...",
                "admin_access_rules": "/api/access/...",
                "business_mock_objects": "/api/business/...",
            },
        }
    )


urlpatterns = [
    path("", root),
    path("api/auth/", include("accounts.urls")),
    path("api/access/", include("access_control.urls")),
    path("api/business/", include("business.urls")),
]
