from dataclasses import dataclass
from datetime import timedelta

import jwt
from django.conf import settings
from django.utils import timezone
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import Usuario


@dataclass
class ApiUser:
    id: int
    conta_id: str
    nome: str
    email: str
    perfil: str
    ativo: bool = True

    @property
    def is_authenticated(self):
        return True


def issue_tokens(user):
    now = timezone.now()
    base = {"sub": str(user.id), "iat": now, "iss": "mercado-liverpoll"}
    access = jwt.encode({**base, "type": "access", "exp": now + timedelta(minutes=settings.JWT_ACCESS_MINUTES)}, settings.SECRET_KEY, algorithm="HS256")
    refresh = jwt.encode({**base, "type": "refresh", "exp": now + timedelta(days=settings.JWT_REFRESH_DAYS)}, settings.SECRET_KEY, algorithm="HS256")
    return {"access": access, "refresh": refresh, "token_type": "Bearer", "expires_in": settings.JWT_ACCESS_MINUTES * 60}


def decode_token(token, expected_type):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"], issuer="mercado-liverpoll")
    except jwt.PyJWTError as exc:
        raise AuthenticationFailed("Token inválido ou expirado.") from exc
    if payload.get("type") != expected_type:
        raise AuthenticationFailed("Tipo de token inválido.")
    try:
        return Usuario.objects.get(pk=int(payload["sub"]), ativo=True)
    except (KeyError, TypeError, ValueError, Usuario.DoesNotExist) as exc:
        raise AuthenticationFailed("Usuário não encontrado ou inativo.") from exc


class AccessTokenAuthentication(BaseAuthentication):
    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not header:
            return None
        parts = header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise AuthenticationFailed("Use Authorization: Bearer <token>.")
        user = decode_token(parts[1], "access")
        return ApiUser(user.id, user.conta_id, user.nome, user.email, user.perfil), parts[1]
