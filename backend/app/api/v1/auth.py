
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import (
    SignupRequest,
    LoginRequest,
    AuthResponse,
    UserResponse,
)
from app.services.auth_service import (
    register_customer,
    authenticate_customer,
    create_refresh_session,
    rotate_refresh_session,
    revoke_refresh_session,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


def set_auth_cookies(
    response: Response,
    user: User,
    refresh_token: str,
):
    """Set secure HTTP-only authentication cookies."""

    access_token = create_access_token(
        user_id=str(user.id),
        role=user.role,
    )

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/api/v1/auth",
    )


def clear_auth_cookies(response: Response):
    response.delete_cookie(
        key="access_token",
        path="/",
        secure=settings.COOKIE_SECURE,
        httponly=True,
        samesite=settings.COOKIE_SAMESITE,
    )

    response.delete_cookie(
        key="refresh_token",
        path="/api/v1/auth",
        secure=settings.COOKIE_SECURE,
        httponly=True,
        samesite=settings.COOKIE_SAMESITE,
    )


@router.post(
    "/signup",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(
    data: SignupRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    try:
        user = register_customer(db, data)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    refresh_token = create_refresh_session(
        db,
        user.id,
    )

    set_auth_cookies(
        response,
        user,
        refresh_token,
    )

    return {
        "message": "Customer registered successfully",
        "user": user,
    }


@router.post(
    "/login",
    response_model=AuthResponse,
)
def login(
    data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    user = authenticate_customer(
        db,
        str(data.email),
        data.password,
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    refresh_token = create_refresh_session(
        db,
        user.id,
    )

    set_auth_cookies(
        response,
        user,
        refresh_token,
    )

    return {
        "message": "Login successful",
        "user": user,
    }


@router.post("/refresh")
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    raw_token = request.cookies.get("refresh_token")

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing",
        )

    result = rotate_refresh_session(
        db,
        raw_token,
    )

    if not result:
        clear_auth_cookies(response)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user, new_refresh_token = result

    set_auth_cookies(
        response,
        user,
        new_refresh_token,
    )

    return {
        "message": "Token refreshed successfully",
    }


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    raw_token = request.cookies.get("refresh_token")

    if raw_token:
        revoke_refresh_session(
            db,
            raw_token,
        )

    clear_auth_cookies(response)

    return {
        "message": "Logout successful",
    }


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return current_user
