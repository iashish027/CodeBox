import jwt
from fastapi import Cookie, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config.env import get_env
from app.shared.errors.api_error import ApiError

_bearer_scheme = HTTPBearer(auto_error=False)


def verify_access_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    access_token: str | None = Cookie(default=None, alias="access_token"),
) -> dict[str, object]:
    token = credentials.credentials if credentials else access_token
    if not token:
        raise ApiError(401, "AUTH_INVALID", "Access token missing", "USER")

    try:
        return jwt.decode(token, get_env().JWT_SECRET or "", algorithms=["HS256"])
    except jwt.PyJWTError as error:
        raise ApiError(401, "AUTH_EXPIRED", "Invalid or expired token", "USER") from error
