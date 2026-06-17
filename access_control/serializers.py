"""Сериализаторы для административного API управления правами."""
from rest_framework import serializers

from .models import AccessRoleRule, BusinessElement, Role

PERMISSION_FIELDS = [
    "read_permission",
    "read_all_permission",
    "create_permission",
    "update_permission",
    "update_all_permission",
    "delete_permission",
    "delete_all_permission",
]


class RoleSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=50)
    description = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class BusinessElementSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    description = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class AccessRuleSerializer(serializers.Serializer):
    role_id = serializers.IntegerField()
    element_id = serializers.IntegerField()
    read_permission = serializers.BooleanField(required=False, default=False)
    read_all_permission = serializers.BooleanField(required=False, default=False)
    create_permission = serializers.BooleanField(required=False, default=False)
    update_permission = serializers.BooleanField(required=False, default=False)
    update_all_permission = serializers.BooleanField(required=False, default=False)
    delete_permission = serializers.BooleanField(required=False, default=False)
    delete_all_permission = serializers.BooleanField(required=False, default=False)

    def validate_role_id(self, value):
        if not Role.objects.filter(id=value).exists():
            raise serializers.ValidationError("Роль не найдена.")
        return value

    def validate_element_id(self, value):
        if not BusinessElement.objects.filter(id=value).exists():
            raise serializers.ValidationError("Объект приложения не найден.")
        return value


class AccessRuleUpdateSerializer(serializers.Serializer):
    """Частичное обновление — только флаги прав."""

    read_permission = serializers.BooleanField(required=False)
    read_all_permission = serializers.BooleanField(required=False)
    create_permission = serializers.BooleanField(required=False)
    update_permission = serializers.BooleanField(required=False)
    update_all_permission = serializers.BooleanField(required=False)
    delete_permission = serializers.BooleanField(required=False)
    delete_all_permission = serializers.BooleanField(required=False)


def serialize_rule(rule: AccessRoleRule) -> dict:
    data = {
        "id": rule.id,
        "role_id": rule.role_id,
        "role": rule.role.name,
        "element_id": rule.element_id,
        "element": rule.element.name,
    }
    for field in PERMISSION_FIELDS:
        data[field] = getattr(rule, field)
    return data
