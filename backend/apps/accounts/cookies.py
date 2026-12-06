from django.conf import settings
from rest_framework_simplejwt.settings import api_settings

COOKIE_PATH = "/api/auth/"


def set_refresh_cookie(response, token: str) -> None:
    """The refresh token lives only in an httpOnly, SameSite=Strict cookie (never readable by JS)."""
    response.set_cookie(
        settings.REFRESH_COOKIE_NAME,
        token,
        max_age=int(api_settings.REFRESH_TOKEN_LIFETIME.total_seconds()),
        httponly=True,
        secure=not settings.DEBUG,
        samesite="Strict",
        path=COOKIE_PATH,
    )


def clear_refresh_cookie(response) -> None:
    response.delete_cookie(settings.REFRESH_COOKIE_NAME, path=COOKIE_PATH, samesite="Strict")
