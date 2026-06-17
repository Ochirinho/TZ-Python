"""
Модели системы разграничения прав доступа (RBAC).

Схема (см. README.md, раздел "Авторизация"):

  roles ---------------< access_roles_rules >--------------- business_elements

* roles              — роли в системе (admin, manager, user, guest);
* business_elements  — объекты приложения, к которым разграничивается доступ
                       (users, products, orders, stores, access_rules);
* access_roles_rules — что конкретная роль может делать с конкретным объектом.

В access_roles_rules для каждого действия (read/update/delete) есть ДВА флага:
  *_permission      — действие над объектами, КОТОРЫЕ СОЗДАЛ САМ пользователь;
  *_all_permission  — действие над ВСЕМИ объектами (чужими в том числе).
Для create признак владения не имеет смысла -> только create_permission.
"""
from django.db import models


class Role(models.Model):
    """Роль пользователя в системе."""

    name = models.CharField(max_length=50, unique=True)
    description = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "roles"

    def __str__(self):
        return self.name


class BusinessElement(models.Model):
    """Объект (ресурс) приложения, к которому разграничивается доступ."""

    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "business_elements"

    def __str__(self):
        return self.name


class AccessRoleRule(models.Model):
    """Правило доступа конкретной роли к конкретному объекту приложения."""

    role = models.ForeignKey(
        Role, on_delete=models.CASCADE, related_name="rules"
    )
    element = models.ForeignKey(
        BusinessElement, on_delete=models.CASCADE, related_name="rules"
    )

    # Чтение
    read_permission = models.BooleanField(default=False)       # свои объекты
    read_all_permission = models.BooleanField(default=False)   # все объекты
    # Создание
    create_permission = models.BooleanField(default=False)
    # Изменение
    update_permission = models.BooleanField(default=False)     # свои объекты
    update_all_permission = models.BooleanField(default=False)  # все объекты
    # Удаление
    delete_permission = models.BooleanField(default=False)     # свои объекты
    delete_all_permission = models.BooleanField(default=False)  # все объекты

    class Meta:
        db_table = "access_roles_rules"
        unique_together = ("role", "element")

    def __str__(self):
        return f"{self.role.name} -> {self.element.name}"
