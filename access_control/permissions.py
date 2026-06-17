"""
Логика авторизации (проверки прав доступа).

Здесь НЕ используются "коробочные" permission-классы DRF. Вместо этого:
  * authorize(...)   — проверяет право на действие над конкретным объектом
                       (с учётом владения объектом);
  * read_scope(...)  — определяет, какие объекты роль может читать в списке:
                       'all' (все), 'own' (только свои) или None (нельзя).

Исключения отображаются DRF в корректные HTTP-статусы автоматически,
т.к. они унаследованы от APIException и имеют нужный status_code:
  * NotAuthenticated -> 401  (юзер не определён по запросу);
  * AccessForbidden  -> 403  (юзер определён, но ресурс ему недоступен).
"""
from rest_framework.exceptions import APIException

from .models import AccessRoleRule

# Для каждого "владельческого" действия — пара флагов (свои, все).
ACTION_FLAGS = {
    "read": ("read_permission", "read_all_permission"),
    "update": ("update_permission", "update_all_permission"),
    "delete": ("delete_permission", "delete_all_permission"),
}


class NotAuthenticated(APIException):
    status_code = 401
    default_detail = "Не удалось определить пользователя по запросу."
    default_code = "not_authenticated"


class AccessForbidden(APIException):
    status_code = 403
    default_detail = "Доступ к запрашиваемому ресурсу запрещён."
    default_code = "forbidden"


def _get_rule(user, element_name):
    """Возвращает правило (role, element) или None, если правила нет."""
    if user is None or user.role_id is None:
        return None
    return (
        AccessRoleRule.objects.filter(
            role_id=user.role_id, element__name=element_name
        ).first()
    )


def require_authenticated(user):
    """Бросает 401, если пользователь не определён."""
    if user is None:
        raise NotAuthenticated()


def authorize(user, element_name, action, owner_id=None):
    """
    Проверяет право пользователя на действие над конкретным объектом.

    :param user:         request.current_user (или None);
    :param element_name: имя объекта приложения (например, "products");
    :param action:       "read" | "create" | "update" | "delete";
    :param owner_id:     id владельца объекта (для read/update/delete одного
                         объекта). Если None — признак владения не проверяется
                         (используйте для действий, не привязанных к объекту).

    Поднимает NotAuthenticated (401) или AccessForbidden (403).
    """
    require_authenticated(user)

    rule = _get_rule(user, element_name)
    if rule is None:
        raise AccessForbidden()

    if action == "create":
        if rule.create_permission:
            return
        raise AccessForbidden()

    if action not in ACTION_FLAGS:
        raise AccessForbidden(detail=f"Неизвестное действие: {action}")

    own_flag, all_flag = ACTION_FLAGS[action]

    # Право на все объекты — разрешаем безусловно.
    if getattr(rule, all_flag):
        return

    # Право только на свои объекты — разрешаем, если пользователь владелец.
    if getattr(rule, own_flag) and owner_id is not None and owner_id == user.id:
        return

    raise AccessForbidden()


def read_scope(user, element_name):
    """
    Определяет область чтения списка объектов для роли пользователя:
      'all'  — видны все объекты;
      'own'  — видны только объекты, созданные пользователем;
      None   — чтение запрещено.
    """
    require_authenticated(user)
    rule = _get_rule(user, element_name)
    if rule is None:
        return None
    if rule.read_all_permission:
        return "all"
    if rule.read_permission:
        return "own"
    return None
