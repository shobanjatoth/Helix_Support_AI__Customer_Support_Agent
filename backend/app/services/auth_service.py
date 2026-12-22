
# import uuid

# from datetime import datetime, timedelta, timezone

# from sqlalchemy import select
# from sqlalchemy.orm import Session

# from app.core.config import settings
# from app.core.security import (
#     hash_password,
#     verify_password,
#     generate_refresh_token,
#     hash_refresh_token,
# )
# from app.models.user import User
# from app.models.customer_profile import CustomerProfile
# from app.models.refresh_token import RefreshToken
# from app.schemas.auth import SignupRequest


# def register_customer(
#     db: Session,
#     data: SignupRequest,
# ) -> User:
#     """Register a customer and create their profile."""

#     existing_user = db.scalar(
#         select(User).where(
#             User.email == str(data.email).lower()
#         )
#     )

#     if existing_user:
#         raise ValueError("Email is already registered")

#     user = User(
#         email=str(data.email).lower(),
#         password_hash=hash_password(data.password),
#         role="customer",
#         is_active=True,
#         is_verified=False,
#     )

#     try:
#         db.add(user)
#         db.flush()

#         profile = CustomerProfile(
#             user_id=user.id,
#             full_name=data.full_name,
#             phone=data.phone,
#         )

#         db.add(profile)
#         db.commit()
#         db.refresh(user)

#         return user

#     except Exception:
#         db.rollback()
#         raise


# def authenticate_customer(
#     db: Session,
#     email: str,
#     password: str,
# ) -> User | None:
#     """Authenticate a customer using email and password."""

#     user = db.scalar(
#         select(User).where(
#             User.email == email.lower()
#         )
#     )

#     if not user:
#         return None

#     if not verify_password(password, user.password_hash):
#         return None

#     if not user.is_active:
#         return None

#     return user


# def create_refresh_session(
#     db: Session,
#     user_id: uuid.UUID,
# ) -> str:
#     """Create and persist a refresh token."""

#     raw_token = generate_refresh_token()

#     token_record = RefreshToken(
#         user_id=user_id,
#         token_hash=hash_refresh_token(raw_token),
#         expires_at=(
#             datetime.now(timezone.utc)
#             + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
#         ),
#     )

#     db.add(token_record)
#     db.commit()

#     return raw_token


# def rotate_refresh_session(
#     db: Session,
#     raw_token: str,
# ) -> tuple[User, str] | None:
#     """Validate and rotate a refresh token."""

#     token_record = db.scalar(
#         select(RefreshToken).where(
#             RefreshToken.token_hash
#             == hash_refresh_token(raw_token)
#         )
#     )

#         now = datetime.now(timezone.utc)

#     if not token_record:
#         return None

#     if token_record.revoked_at is not None:
#         return None

#     expires_at = token_record.expires_at

#     # SQLite may return a naive datetime even when timezone=True.
#     # Treat naive timestamps as UTC.
#     if expires_at.tzinfo is None:
#         expires_at = expires_at.replace(tzinfo=timezone.utc)

#     if expires_at <= now:
#         return None
#     user = db.get(User, token_record.user_id)

#     if not user or not user.is_active:
#         return None

#     # Revoke the old refresh token.
#     token_record.revoked_at = now

#     # Generate a new refresh token.
#     new_raw_token = generate_refresh_token()

#     new_record = RefreshToken(
#         user_id=user.id,
#         token_hash=hash_refresh_token(new_raw_token),
#         expires_at=(
#             now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
#         ),
#     )

#     db.add(new_record)
#     db.commit()

#     return user, new_raw_token


# def revoke_refresh_session(
#     db: Session,
#     raw_token: str,
# ) -> None:
#     """Revoke a refresh token during logout."""

#     token_record = db.scalar(
#         select(RefreshToken).where(
#             RefreshToken.token_hash
#             == hash_refresh_token(raw_token)
#         )
#     )

#     if token_record and token_record.revoked_at is None:
#         token_record.revoked_at = datetime.now(timezone.utc)
#         db.commit()
















import uuid

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    hash_password,
    verify_password,
    generate_refresh_token,
    hash_refresh_token,
)
from app.models.user import User
from app.models.customer_profile import CustomerProfile
from app.models.refresh_token import RefreshToken
from app.schemas.auth import SignupRequest


def register_customer(
    db: Session,
    data: SignupRequest,
) -> User:
    """Register a customer and create their profile."""

    email = str(data.email).lower()

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user:
        raise ValueError("Email is already registered")

    user = User(
        email=email,
        password_hash=hash_password(data.password),
        role="customer",
        is_active=True,
        is_verified=False,
    )

    try:
        db.add(user)
        db.flush()

        profile = CustomerProfile(
            user_id=user.id,
            full_name=data.full_name,
            phone=data.phone,
        )

        db.add(profile)

        db.commit()
        db.refresh(user)

        return user

    except Exception:
        db.rollback()
        raise


def authenticate_customer(
    db: Session,
    email: str,
    password: str,
) -> User | None:
    """Authenticate a customer using email and password."""

    user = db.scalar(
        select(User).where(
            User.email == email.lower()
        )
    )

    if not user:
        return None

    if not verify_password(password, user.password_hash):
        return None

    if not user.is_active:
        return None

    return user


def create_refresh_session(
    db: Session,
    user_id: uuid.UUID,
) -> str:
    """Create and persist a refresh token."""

    raw_token = generate_refresh_token()

    token_record = RefreshToken(
        user_id=user_id,
        token_hash=hash_refresh_token(raw_token),
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(
                days=settings.REFRESH_TOKEN_EXPIRE_DAYS
            )
        ),
    )

    try:
        db.add(token_record)
        db.commit()

        return raw_token

    except Exception:
        db.rollback()
        raise


def rotate_refresh_session(
    db: Session,
    raw_token: str,
) -> tuple[User, str] | None:
    """Validate and rotate a refresh token."""

    token_hash = hash_refresh_token(raw_token)

    token_record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash
        )
    )

    if not token_record:
        return None

    now = datetime.now(timezone.utc)

    if token_record.revoked_at is not None:
        return None

    expires_at = token_record.expires_at

    # SQLite may return a naive datetime even when timezone=True.
    # Treat naive timestamps as UTC.
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(
            tzinfo=timezone.utc
        )

    if expires_at <= now:
        return None

    user = db.get(User, token_record.user_id)

    if not user or not user.is_active:
        return None

    try:
        # Revoke the old refresh token.
        token_record.revoked_at = now

        # Generate a new refresh token.
        new_raw_token = generate_refresh_token()

        new_record = RefreshToken(
            user_id=user.id,
            token_hash=hash_refresh_token(new_raw_token),
            expires_at=(
                now + timedelta(
                    days=settings.REFRESH_TOKEN_EXPIRE_DAYS
                )
            ),
        )

        db.add(new_record)
        db.commit()

        return user, new_raw_token

    except Exception:
        db.rollback()
        raise


def revoke_refresh_session(
    db: Session,
    raw_token: str,
) -> None:
    """Revoke a refresh token during logout."""

    token_record = db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash
            == hash_refresh_token(raw_token)
        )
    )

    if token_record and token_record.revoked_at is None:
        token_record.revoked_at = datetime.now(timezone.utc)

        db.commit()
