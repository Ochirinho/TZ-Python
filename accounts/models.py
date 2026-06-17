"""
Модели пользователя и сессии.

User — собственная модель (НЕ наследует AbstractUser/AbstractBaseUser),
чтобы наглядно показать, что вся работа с учётной записью реализована вручную.

Session — серверная запись о выданном токене. Нужна для:
  * настоящего logout (помечаем is_active=False — токен перестаёт работать);
  * "удаления" аккаунта (гасим все сессии пользователя).
"""
from django.db import models


class User(models.Model):
    """Учётная запись пользователя."""

    first_name = models.CharField(max_length=150)            # имя
    last_name = models.CharField(max_length=150, blank=True, default="")   # фамилия
    middle_name = models.CharField(max_length=150, blank=True, default="")  # отчество

    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)

    role = models.ForeignKey(
        "access_control.Role",
        on_delete=models.PROTECT,
        related_name="users",
        null=True,
    )

    # Мягкое удаление: запись остаётся в БД, но войти нельзя.
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.email

    @property
    def full_name(self) -> str:
        parts = [self.last_name, self.first_name, self.middle_name]
        return " ".join(p for p in parts if p).strip()


class Session(models.Model):
    """Активная сессия (выданный токен) пользователя."""

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="sessions"
    )
    jti = models.CharField(max_length=64, unique=True)  # совпадает с jti в JWT
    expires_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sessions"

    def __str__(self):
        return f"session<{self.jti[:8]}> of {self.user.email}"
