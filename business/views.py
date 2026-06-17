"""
Mock-View бизнес-объектов.

Каждый запрос проходит через систему авторизации:
  * нет залогиненного пользователя              -> 401;
  * пользователь есть, но прав на ресурс нет    -> 403;
  * права есть                                   -> выдаётся ресурс.

На списках учитывается область видимости (все объекты / только свои).
"""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from access_control.permissions import (
    AccessForbidden,
    authorize,
    read_scope,
    require_authenticated,
)

from .mock_data import ORDERS, PRODUCTS, next_id


def _resolve_owner_id(owner_email):
    """email владельца -> id пользователя (или None)."""
    user = User.objects.filter(email=owner_email).first()
    return user.id if user else None


class MockResourceListView(APIView):
    """Базовый класс: список + создание объекта."""

    element_name = None     # имя объекта приложения в access_roles_rules
    dataset = None          # список словарей из mock_data

    def get(self, request):
        user = request.current_user
        scope = read_scope(user, self.element_name)  # бросит 401, если не залогинен
        if scope is None:
            raise AccessForbidden()

        if scope == "all":
            items = list(self.dataset)
        else:  # 'own' — только объекты текущего пользователя
            items = [o for o in self.dataset if o["owner_email"] == user.email]
        return Response({"scope": scope, "count": len(items), "results": items})

    def post(self, request):
        user = request.current_user
        authorize(user, self.element_name, "create")  # 401/403 при отсутствии прав

        payload = dict(request.data)
        payload.pop("id", None)
        payload.pop("owner_email", None)
        new_obj = {"id": next_id(self.dataset), "owner_email": user.email, **payload}
        self.dataset.append(new_obj)
        return Response(new_obj, status=status.HTTP_201_CREATED)


class MockResourceDetailView(APIView):
    """Базовый класс: чтение/изменение/удаление одного объекта."""

    element_name = None
    dataset = None

    def _find(self, obj_id):
        return next((o for o in self.dataset if o["id"] == obj_id), None)

    def get(self, request, obj_id):
        user = request.current_user
        require_authenticated(user)
        obj = self._find(obj_id)
        if obj is None:
            return Response({"detail": "Объект не найден."}, status=status.HTTP_404_NOT_FOUND)
        authorize(user, self.element_name, "read", owner_id=_resolve_owner_id(obj["owner_email"]))
        return Response(obj)

    def patch(self, request, obj_id):
        user = request.current_user
        require_authenticated(user)
        obj = self._find(obj_id)
        if obj is None:
            return Response({"detail": "Объект не найден."}, status=status.HTTP_404_NOT_FOUND)
        authorize(user, self.element_name, "update", owner_id=_resolve_owner_id(obj["owner_email"]))

        for key, value in request.data.items():
            if key not in ("id", "owner_email"):
                obj[key] = value
        return Response(obj)

    def delete(self, request, obj_id):
        user = request.current_user
        require_authenticated(user)
        obj = self._find(obj_id)
        if obj is None:
            return Response({"detail": "Объект не найден."}, status=status.HTTP_404_NOT_FOUND)
        authorize(user, self.element_name, "delete", owner_id=_resolve_owner_id(obj["owner_email"]))
        self.dataset.remove(obj)
        return Response(status=status.HTTP_204_NO_CONTENT)


# --- Конкретные ресурсы -----------------------------------------------------
class ProductListView(MockResourceListView):
    element_name = "products"
    dataset = PRODUCTS


class ProductDetailView(MockResourceDetailView):
    element_name = "products"
    dataset = PRODUCTS


class OrderListView(MockResourceListView):
    element_name = "orders"
    dataset = ORDERS


class OrderDetailView(MockResourceDetailView):
    element_name = "orders"
    dataset = ORDERS
