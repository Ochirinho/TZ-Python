"""
Низкоуровневые примитивы собственной аутентификации.

  * пароли  -> bcrypt (соль генерируется автоматически, в БД хранится только хэш);
  * токены  -> JWT (PyJWT), внутри: sub=user_id, jti=id сессии, exp=срок жизни.

Токен сам по себе stateless, НО его валидность дополнительно проверяется по
таблице sessions (поле jti) — это позволяет реализовать настоящий logout
(инвалидацию токена на стороне сервера). См. middleware.py.
"""
import datetime
import uuid

import bcrypt
import jwt
from django.conf import settings


# --- Пароли -----------------------------------------------------------------
def hash_password(raw_password: str) -> str:
    """Возвращает bcrypt-хэш пароля (строкой) для хранения в БД."""
    salt = bcrypt.gensalt()
    digest = bcrypt.hashpw(raw_password.encode("utf-8"), salt)
    return digest.decode("utf-8")


def verify_password(raw_password: str, password_hash: str) -> bool:
    """Сравнивает введённый пароль с хэшем из БД."""
    try:
        return bcrypt.checkpw(
            raw_password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


# --- JWT --------------------------------------------------------------------
def new_jti() -> str:
    """Уникальный идентификатор токена/сессии."""
    return uuid.uuid4().hex


def create_access_token(user_id: int, jti: str):
    """
    Создаёт JWT и возвращает кортеж (token, expires_at).
    expires_at нужен, чтобы сохранить тот же срок в таблице sessions.
    """
    now = datetime.datetime.now(datetime.timezone.utc)
    expires_at = now + settings.ACCESS_TOKEN_LIFETIME
    payload = {
        "sub": str(user_id),
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, expires_at


def decode_access_token(token: str):
    """
    Декодирует и валидирует подпись/срок токена.
    Возвращает payload (dict) или None, если токен невалиден/просрочен.
    """
    try:
        return jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
    except jwt.PyJWTError:
        return None
