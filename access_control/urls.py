"""Маршруты административного API управления правами."""
from django.urls import path

from .views import (
    AccessRuleDetailView,
    AccessRuleListView,
    BusinessElementListView,
    RoleListView,
)

urlpatterns = [
    path("roles", RoleListView.as_view()),
    path("elements", BusinessElementListView.as_view()),
    path("rules", AccessRuleListView.as_view()),
    path("rules/<int:rule_id>", AccessRuleDetailView.as_view()),
]
