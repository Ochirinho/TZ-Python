"""
Административный API управления правами доступа.

Доступен только пользователю, у роли которого есть права на объект
"access_rules" (в сидах это роль admin). Проверка идёт через ту же
самую систему authorize(...), что и для бизнес-объектов — отдельной
"захардкоженной" проверки на admin нет.
"""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AccessRoleRule, BusinessElement, Role
from .permissions import authorize
from .serializers import (
    AccessRuleSerializer,
    AccessRuleUpdateSerializer,
    BusinessElementSerializer,
    RoleSerializer,
    PERMISSION_FIELDS,
    serialize_rule,
)

ELEMENT = "access_rules"  # объект приложения, отвечающий за сами правила


class RoleListView(APIView):
    def get(self, request):
        authorize(request.current_user, ELEMENT, "read")
        roles = Role.objects.all().order_by("id")
        return Response(
            [{"id": r.id, "name": r.name, "description": r.description} for r in roles]
        )

    def post(self, request):
        authorize(request.current_user, ELEMENT, "create")
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if Role.objects.filter(name=serializer.validated_data["name"]).exists():
            return Response({"detail": "Роль уже существует."}, status=status.HTTP_409_CONFLICT)
        role = Role.objects.create(**serializer.validated_data)
        return Response(
            {"id": role.id, "name": role.name, "description": role.description},
            status=status.HTTP_201_CREATED,
        )


class BusinessElementListView(APIView):
    def get(self, request):
        authorize(request.current_user, ELEMENT, "read")
        elements = BusinessElement.objects.all().order_by("id")
        return Response(
            [{"id": e.id, "name": e.name, "description": e.description} for e in elements]
        )

    def post(self, request):
        authorize(request.current_user, ELEMENT, "create")
        serializer = BusinessElementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if BusinessElement.objects.filter(name=serializer.validated_data["name"]).exists():
            return Response({"detail": "Объект уже существует."}, status=status.HTTP_409_CONFLICT)
        element = BusinessElement.objects.create(**serializer.validated_data)
        return Response(
            {"id": element.id, "name": element.name, "description": element.description},
            status=status.HTTP_201_CREATED,
        )


class AccessRuleListView(APIView):
    """GET — список всех правил; POST — создать правило."""

    def get(self, request):
        authorize(request.current_user, ELEMENT, "read")
        rules = AccessRoleRule.objects.select_related("role", "element").order_by("id")
        return Response([serialize_rule(r) for r in rules])

    def post(self, request):
        authorize(request.current_user, ELEMENT, "create")
        serializer = AccessRuleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if AccessRoleRule.objects.filter(
            role_id=data["role_id"], element_id=data["element_id"]
        ).exists():
            return Response(
                {"detail": "Правило для этой пары роль/объект уже есть. Используйте PATCH."},
                status=status.HTTP_409_CONFLICT,
            )

        rule = AccessRoleRule.objects.create(**data)
        rule = AccessRoleRule.objects.select_related("role", "element").get(id=rule.id)
        return Response(serialize_rule(rule), status=status.HTTP_201_CREATED)


class AccessRuleDetailView(APIView):
    """GET / PATCH / DELETE конкретного правила по id."""

    def _get_object(self, rule_id):
        return (
            AccessRoleRule.objects.select_related("role", "element")
            .filter(id=rule_id)
            .first()
        )

    def get(self, request, rule_id):
        authorize(request.current_user, ELEMENT, "read")
        rule = self._get_object(rule_id)
        if rule is None:
            return Response({"detail": "Правило не найдено."}, status=status.HTTP_404_NOT_FOUND)
        return Response(serialize_rule(rule))

    def patch(self, request, rule_id):
        authorize(request.current_user, ELEMENT, "update")
        rule = self._get_object(rule_id)
        if rule is None:
            return Response({"detail": "Правило не найдено."}, status=status.HTTP_404_NOT_FOUND)

        serializer = AccessRuleUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        for field in PERMISSION_FIELDS:
            if field in serializer.validated_data:
                setattr(rule, field, serializer.validated_data[field])
        rule.save()
        return Response(serialize_rule(rule))

    def delete(self, request, rule_id):
        authorize(request.current_user, ELEMENT, "delete")
        rule = self._get_object(rule_id)
        if rule is None:
            return Response({"detail": "Правило не найдено."}, status=status.HTTP_404_NOT_FOUND)
        rule.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
