"""
Собственное middleware аутентификации.

Перед обработкой каждого запроса:
  1) достаём токен из заголовка `Authorization: Bearer <token>`
     или из куки `access_token`;
  2) валидируем JWT (подпись + срок);
  3) по jti находим АКТИВНУЮ и непросроченную сессию;
  4) проверяем, что пользователь активен (is_active=True);
  5) кладём пользователя в `request.current_user` (или None).

Важно: используем именно `request.current_user`, а не `request.user`,
чтобы не конфликтовать с механизмом DRF (его собственный request.user
мы намеренно не задействуем — auth-классы DRF отключены в settings).
"""
from django.utils import timezone

from .models import Session, User
from .security import decode_access_token


class AuthenticationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.current_user = None
        request.auth_session = None

        token = self._extract_token(request)
        if token:
            user, session = self._resolve(token)
            request.current_user = user
            request.auth_session = session

        return self.get_response(request)

    @staticmethod
    def _extract_token(request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if header.startswith("Bearer "):
            return header[len("Bearer "):].strip()
        return request.COOKIES.get("access_token")

    @staticmethod
    def _resolve(token):
        payload = decode_access_token(token)
        if not payload:
            return None, None

        jti = payload.get("jti")
        user_id = payload.get("sub")
        if not jti or not user_id:
            return None, None

        session = (
            Session.objects.filter(jti=jti, is_active=True).first()
        )
        if session is None or session.expires_at <= timezone.now():
            return None, None

        try:
            user = User.objects.select_related("role").get(
                id=int(user_id), is_active=True
            )
        except (User.DoesNotExist, ValueError, TypeError):
            return None, None

        # Сессия должна принадлежать тому же пользователю, что и в токене.
        if session.user_id != user.id:
            return None, None

        return user, session
