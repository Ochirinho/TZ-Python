"""
Команда заполнения БД тестовыми данными:

    python manage.py seed

Создаёт роли, объекты приложения, матрицу прав и тестовых пользователей,
чтобы можно было сразу продемонстрировать работу системы.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from accounts.security import hash_password
from access_control.models import AccessRoleRule, BusinessElement, Role
from access_control.serializers import PERMISSION_FIELDS

# Объекты приложения, к которым разграничивается доступ.
ELEMENTS = {
    "users": "Учётные записи пользователей",
    "products": "Товары",
    "orders": "Заказы",
    "stores": "Магазины",
    "access_rules": "Правила доступа (управление RBAC)",
}

# Роли.
ROLES = {
    "admin": "Администратор — полный доступ",
    "manager": "Менеджер — управление товарами и заказами",
    "user": "Обычный пользователь",
    "guest": "Гость — только просмотр каталога",
}


def perms(*flags):
    """Удобный конструктор набора прав: перечисляем только включённые флаги."""
    result = {field: False for field in PERMISSION_FIELDS}
    for flag in flags:
        result[flag] = True
    return result


# Матрица прав: роль -> объект -> набор флагов.
FULL = perms(*PERMISSION_FIELDS)

RULES = {
    "admin": {name: FULL for name in ELEMENTS},
    "manager": {
        "products": perms("read_all_permission", "create_permission",
                          "update_all_permission", "delete_all_permission"),
        "orders": perms("read_all_permission", "update_all_permission"),
        "users": perms("read_all_permission"),
        "stores": perms("read_all_permission", "create_permission",
                        "update_all_permission", "delete_all_permission"),
        "access_rules": perms(),
    },
    "user": {
        "products": perms("read_all_permission"),
        "orders": perms("read_permission", "create_permission",
                        "update_permission", "delete_permission"),
        "users": perms("read_permission", "update_permission"),
        "stores": perms("read_all_permission"),
        "access_rules": perms(),
    },
    "guest": {
        "products": perms("read_all_permission"),
        "orders": perms(),
        "users": perms(),
        "stores": perms("read_all_permission"),
        "access_rules": perms(),
    },
}

# Тестовые пользователи (пароль у всех — Password123).
TEST_USERS = [
    {"email": "admin@example.com", "first_name": "Алиса", "last_name": "Админова", "role": "admin"},
    {"email": "manager@example.com", "first_name": "Максим", "last_name": "Менеджеров", "role": "manager"},
    {"email": "user@example.com", "first_name": "Иван", "last_name": "Пользователев", "role": "user"},
    {"email": "guest@example.com", "first_name": "Гость", "last_name": "Гостев", "role": "guest"},
]
DEFAULT_PASSWORD = "Password123"


class Command(BaseCommand):
    help = "Заполняет БД тестовыми данными (роли, объекты, правила, пользователи)."

    @transaction.atomic
    def handle(self, *args, **options):
        roles = {}
        for name, desc in ROLES.items():
            role, _ = Role.objects.update_or_create(
                name=name, defaults={"description": desc}
            )
            roles[name] = role

        elements = {}
        for name, desc in ELEMENTS.items():
            element, _ = BusinessElement.objects.update_or_create(
                name=name, defaults={"description": desc}
            )
            elements[name] = element

        rules_count = 0
        for role_name, by_element in RULES.items():
            for element_name, flags in by_element.items():
                AccessRoleRule.objects.update_or_create(
                    role=roles[role_name],
                    element=elements[element_name],
                    defaults=flags,
                )
                rules_count += 1

        for spec in TEST_USERS:
            User.objects.update_or_create(
                email=spec["email"],
                defaults={
                    "first_name": spec["first_name"],
                    "last_name": spec["last_name"],
                    "role": roles[spec["role"]],
                    "is_active": True,
                    "password_hash": hash_password(DEFAULT_PASSWORD),
                },
            )

        self.stdout.write(self.style.SUCCESS(
            f"Готово: ролей={len(roles)}, объектов={len(elements)}, "
            f"правил={rules_count}, пользователей={len(TEST_USERS)}."
        ))
        self.stdout.write(f"Пароль всех тестовых пользователей: {DEFAULT_PASSWORD}")
