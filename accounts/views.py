"""
Модуль "Взаимодействие с пользователем":
регистрация, вход, выход, просмотр/обновление профиля, мягкое удаление.
"""
from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from access_control.models import Role
from access_control.permissions import NotAuthenticated

from .models import Session, User
from .security import create_access_token, hash_password, new_jti, verify_password
from .serializers import (
    LoginSerializer,
    RegisterSerializer,
    UpdateProfileSerializer,
    serialize_user,
)

DEFAULT_ROLE_NAME = "user"


def _issue_session(user: User):
    """Создаёт сессию + JWT для пользователя. Возвращает (token, session)."""
    jti = new_jti()
    token, expires_at = create_access_token(user.id, jti)
    session = Session.objects.create(user=user, jti=jti, expires_at=expires_at)
    return token, session


def _set_auth_cookie(response: Response, token: str):
    response.set_cookie(
        settings.AUTH_COOKIE_NAME,
        token,
        httponly=True,
        samesite="Lax",
        max_age=int(settings.ACCESS_TOKEN_LIFETIME.total_seconds()),
    )


class RegisterView(APIView):
    """POST /api/auth/register — регистрация нового пользователя."""

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Новым пользователям выдаём роль по умолчанию ("user").
        role, _ = Role.objects.get_or_create(
            name=DEFAULT_ROLE_NAME,
            defaults={"description": "Обычный зарегистрированный пользователь"},
        )

        user = User.objects.create(
            first_name=data["first_name"],
            last_name=data.get("last_name", ""),
            middle_name=data.get("middle_name", ""),
            email=data["email"],
            password_hash=hash_password(data["password"]),
            role=role,
        )
        return Response(serialize_user(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """POST /api/auth/login — вход по email и паролю."""

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower().strip()
        password = serializer.validated_data["password"]

        user = User.objects.select_related("role").filter(email=email).first()

        # Единый ответ на "нет такого юзера" и "неверный пароль".
        if user is None or not verify_password(password, user.password_hash):
            return Response(
                {"detail": "Неверный email или пароль."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {"detail": "Учётная запись деактивирована."},
                status=status.HTTP_403_FORBIDDEN,
            )

        token, _ = _issue_session(user)
        response = Response(
            {"access_token": token, "token_type": "Bearer", "user": serialize_user(user)}
        )
        _set_auth_cookie(response, token)
        return response


class LogoutView(APIView):
    """POST /api/auth/logout — выход (инвалидация текущей сессии)."""

    def post(self, request):
        if request.current_user is None:
            raise NotAuthenticated()
        if request.auth_session is not None:
            request.auth_session.is_active = False
            request.auth_session.save(update_fields=["is_active"])
        response = Response({"detail": "Вы вышли из системы."})
        response.delete_cookie(settings.AUTH_COOKIE_NAME)
        return response


class ProfileView(APIView):
    """
    GET    /api/auth/me — текущий профиль.
    PATCH  /api/auth/me — обновление своих данных.
    DELETE /api/auth/me — мягкое удаление аккаунта.
    """

    def get(self, request):
        if request.current_user is None:
            raise NotAuthenticated()
        return Response(serialize_user(request.current_user))

    def patch(self, request):
        user = request.current_user
        if user is None:
            raise NotAuthenticated()

        serializer = UpdateProfileSerializer(instance=user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        for field in ("first_name", "last_name", "middle_name", "email"):
            if field in data:
                setattr(user, field, data[field])
        if "password" in data:
            user.password_hash = hash_password(data["password"])
        user.save()
        return Response(serialize_user(user))

    def delete(self, request):
        user = request.current_user
        if user is None:
            raise NotAuthenticated()

        # Мягкое удаление: запись остаётся, но войти больше нельзя.
        user.is_active = False
        user.save(update_fields=["is_active"])
        # Гасим все сессии пользователя (немедленный logout везде).
        Session.objects.filter(user=user, is_active=True).update(is_active=False)

        response = Response(
            {"detail": "Аккаунт деактивирован (мягкое удаление)."}
        )
        response.delete_cookie(settings.AUTH_COOKIE_NAME)
        return response
