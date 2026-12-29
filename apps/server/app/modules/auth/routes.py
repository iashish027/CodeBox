import re
from typing import Any

from fastapi import APIRouter, Body, Cookie, Depends, Query, Response
from sqlalchemy.orm import Session as DbSession

from app.config.database import get_db
from app.config.env import get_env
from app.modules.auth import services
from app.modules.auth.validator import (
    validate_resend_verification,
    validate_signin,
    validate_signup,
    validate_verify_email,
)
from app.shared.utils.auth import verify_access_token

router = APIRouter()


def _set_refresh_cookie(response: Response, refresh_token: str, refresh_expiry_ms: int) -> None:
    response.set_cookie(
        key="refreshToken",
        value=refresh_token,
        httponly=True,
        secure=get_env().NODE_ENV == "production",
        samesite="strict",
        max_age=refresh_expiry_ms // 1000,
        path="/",
    )


def _access_expiry_seconds() -> int | None:
    value = (get_env().JWT_EXPIRES_IN or "").strip()
    if value.isdigit():
        return int(value)

    match = re.fullmatch(r"(\d+)(ms|s|m|h|d)", value)
    if not match:
        return None

    amount = int(match.group(1))
    unit = match.group(2)
    seconds_per_unit = {"ms": 0.001, "s": 1, "m": 60, "h": 3600, "d": 86400}
    return max(1, int(amount * seconds_per_unit[unit]))


def _set_access_cookie(response: Response, access_token: str) -> None:
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=get_env().NODE_ENV == "production",
        samesite="strict",
        max_age=_access_expiry_seconds(),
        path="/",
    )


def _set_auth_cookies(response: Response, result: dict[str, object]) -> None:
    _set_access_cookie(response, str(result["token"]))
    _set_refresh_cookie(
        response,
        str(result["refreshToken"]),
        int(result["refreshExpiryMs"]),
    )


@router.post("/signup", status_code=201)
def signup(
    response: Response,
    body: dict[str, Any] = Body(default_factory=dict),
    db: DbSession = Depends(get_db),
) -> dict[str, object]:
    email, username, password = validate_signup(body)
    result = services.signup(db, email, username, password)
    _set_auth_cookies(response, result)
    return {
        "user": result["user"],
        "message": result["message"],
    }


@router.post("/signin")
def signin(
    response: Response,
    body: dict[str, Any] = Body(default_factory=dict),
    db: DbSession = Depends(get_db),
) -> dict[str, object]: 
    email, username, password = validate_signin(body)
    result = services.signin(db, email, username, password)
    _set_auth_cookies(response, result)

    return {
        "user": result["user"],
    }


@router.post("/refresh")
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias="refreshToken"),
    db: DbSession = Depends(get_db),
) -> dict[str, object]:
    result = services.refresh(db, refresh_token)
    _set_auth_cookies(response, result)

    return {
        "user": result["user"],
    }


@router.get("/me")
def me(
    claims: dict[str, object] = Depends(verify_access_token),
    db: DbSession = Depends(get_db),
) -> dict[str, object]:
    return {"user": services.get_current_user(db, claims.get("sub"))}


@router.post("/logout")
def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias="refreshToken"),
    db: DbSession = Depends(get_db),
) -> dict[str, str]:
    services.logout(db, refresh_token)
    cookie_options = {
        "httponly": True,
        "secure": get_env().NODE_ENV == "production",
        "samesite": "strict",
        "path": "/",
    }
    response.delete_cookie(key="access_token", **cookie_options)
    response.delete_cookie(key="refreshToken", **cookie_options)
    return {"message": "Signed out successfully."}


@router.get("/verify-email")
def verify_email(
    username: str | None = Query(default=None),
    token: str | None = Query(default=None),
    db: DbSession = Depends(get_db),
) -> dict[str, str]:
    valid_username, valid_token = validate_verify_email(username, token)
    return services.verify_email(db, valid_username, valid_token)


@router.post("/resend-verification")
def resend_verification(
    body: dict[str, Any] = Body(default_factory=dict),
    db: DbSession = Depends(get_db),
) -> dict[str, str]:
    email, username = validate_resend_verification(body)
    return services.resend_verification(db, email, username)
