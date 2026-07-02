import re
from typing import Annotated, Optional

from fastapi import Depends, Header, HTTPException, status

from app.config import Settings, get_settings


USER_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
LOCAL_DEFAULT_USER_ID = "local-user"


def validate_user_id(user_id: str) -> str:
    if not USER_ID_RE.fullmatch(user_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid X-User-Id header",
        )
    return user_id


def get_request_user_id(
    x_user_id: Annotated[Optional[str], Header(alias="X-User-Id")] = None,
    settings: Settings = Depends(get_settings),
) -> str:
    if x_user_id:
        return validate_user_id(x_user_id)
    if settings.is_local:
        return LOCAL_DEFAULT_USER_ID
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="X-User-Id header is required",
    )


def resolve_body_user_id(header_user_id: str, body_user_id: Optional[str]) -> str:
    if body_user_id and header_user_id == LOCAL_DEFAULT_USER_ID:
        return validate_user_id(body_user_id)
    return header_user_id


def validate_cors_origins(origins: list[str], allow_credentials: bool) -> None:
    if allow_credentials and "*" in origins:
        raise ValueError("Wildcard CORS origins cannot be used with credentials enabled")


def public_error_message(exc: Exception, settings: Settings) -> str:
    if isinstance(exc, HTTPException):
        return str(exc.detail)
    if settings.is_local:
        return str(exc)
    return "Internal server error"
