"""Маршруты mock-объектов бизнес-приложения."""
from django.urls import path

from .views import (
    OrderDetailView,
    OrderListView,
    ProductDetailView,
    ProductListView,
)

urlpatterns = [
    path("products", ProductListView.as_view()),
    path("products/<int:obj_id>", ProductDetailView.as_view()),
    path("orders", OrderListView.as_view()),
    path("orders/<int:obj_id>", OrderDetailView.as_view()),
]
