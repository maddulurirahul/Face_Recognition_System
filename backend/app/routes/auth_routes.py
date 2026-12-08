from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Admin
from app.security import (
    ACCESS_TOKEN_MINUTES,
    create_access_token,
    verify_password,
    get_current_admin,
)
from app.services.auth_rate_limit import (
    LoginRateLimitExceeded,
    LoginRateLimitUnavailable,
    clear_failed_logins,
    ensure_login_allowed,
    record_failed_login,
)

router = APIRouter()


def _rate_limit_http_exception(exc: LoginRateLimitExceeded) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many failed login attempts. Try again later.",
        headers={"Retry-After": str(exc.retry_after_seconds)},
    )


def _rate_limit_unavailable_http_exception() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Login protection is temporarily unavailable.",
    )


@router.post("/login")
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client is not None else "unknown"
    try:
        ensure_login_allowed(client_ip)
    except LoginRateLimitExceeded as exc:
        raise _rate_limit_http_exception(exc) from exc
    except LoginRateLimitUnavailable as exc:
        raise _rate_limit_unavailable_http_exception() from exc

    admin = (
        db.query(Admin)
        .filter(Admin.username == form_data.username)
        .first()
    )

    if (
        admin is None
        or not admin.is_active
        or not verify_password(
            form_data.password,
            admin.hashed_password,
        )
    ):
        try:
            record_failed_login(client_ip)
        except LoginRateLimitExceeded as exc:
            raise _rate_limit_http_exception(exc) from exc
        except LoginRateLimitUnavailable as exc:
            raise _rate_limit_unavailable_http_exception() from exc

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        clear_failed_logins(client_ip)
    except LoginRateLimitUnavailable as exc:
        raise _rate_limit_unavailable_http_exception() from exc

    return {
        "access_token": create_access_token(admin.id),
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_MINUTES * 60,
    }


@router.get("/me")
def current_admin(admin: Admin = Depends(get_current_admin)):
    return {
        "id": admin.id,
        "username": admin.username,
        "email": admin.email,
        "is_active": admin.is_active,
    }
