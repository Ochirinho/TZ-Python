"""
Настройки Django-проекта.

Особенности проекта:
- НЕ используется встроенная система аутентификации Django
  (django.contrib.auth) и встроенные сессии Django.
- Аутентификация/авторизация реализованы вручную:
    * хэширование паролей  -> bcrypt          (accounts/security.py)
    * токены доступа        -> JWT (PyJWT)      (accounts/security.py)
    * определение юзера     -> своё middleware  (accounts/middleware.py)
    * проверка прав         -> своя логика      (access_control/permissions.py)
- DRF используется только как удобный слой для разбора запросов,
  валидации (serializers) и формирования JSON-ответов. Его собственные
  authentication_classes / permission_classes ОТКЛЮЧЕНЫ (см. ниже).
"""

import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# В реальном проекте ключ берётся из переменных окружения и не коммитится.
SECRET_KEY = os.environ.get(
    "SECRET_KEY",
    "dev-secret-key-change-me-in-production-please-0123456789",
)

DEBUG = os.environ.get("DEBUG", "1") == "1"

ALLOWED_HOSTS = ["*"]

# --- Приложения -------------------------------------------------------------
# Намеренно НЕ подключаем django.contrib.auth / admin / sessions:
# всю работу с пользователями и правами делаем сами.
INSTALLED_APPS = [
    "django.contrib.contenttypes",  # нужен части механизма ORM
    "rest_framework",
    "accounts",
    "access_control",
    "business",
]

# --- Middleware -------------------------------------------------------------
# Своё middleware определяет request.current_user по токену/куке.
MIDDLEWARE = [
    "django.middleware.common.CommonMiddleware",
    "accounts.middleware.AuthenticationMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": []},
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# --- База данных ------------------------------------------------------------
# По умолчанию SQLite (чтобы проект запускался без настройки Postgres).
# Чтобы переключиться на Postgres — задайте переменную окружения
#   DB_ENGINE=postgres
# и DB_NAME / DB_USER / DB_PASSWORD / DB_HOST / DB_PORT.
if os.environ.get("DB_ENGINE") == "postgres":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "auth_access"),
            "USER": os.environ.get("DB_USER", "postgres"),
            "PASSWORD": os.environ.get("DB_PASSWORD", "postgres"),
            "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
            "PORT": os.environ.get("DB_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# --- DRF --------------------------------------------------------------------
# Ключевой момент задания: отключаем "коробочную" аутентификацию и права DRF.
# Пользователя определяем своим middleware, права — своей логикой.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
    # Только JSON — без браузерного API DRF (чтобы не тянуть staticfiles).
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}

# --- Параметры собственной системы аутентификации --------------------------
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_LIFETIME = timedelta(hours=12)  # срок жизни токена/сессии
AUTH_COOKIE_NAME = "access_token"            # имя куки с токеном

LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
