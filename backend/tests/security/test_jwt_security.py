
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
)


def test_create_and_decode_access_token():
    user_id = "test-user-123"
    role = "customer"

    token = create_access_token(user_id, role)
    payload = decode_access_token(token)

    assert payload["sub"] == user_id
    assert payload["role"] == role
    assert payload["type"] == "access"
    assert payload["exp"] > datetime.now(timezone.utc).timestamp()


def test_expired_token_is_rejected():
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "test-user-123",
        "role": "customer",
        "type": "access",
        "iat": now - timedelta(minutes=10),
        "exp": now - timedelta(minutes=5),
    }

    expired_token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(expired_token)


def test_invalid_signature_is_rejected():
    token = jwt.encode(
        {
            "sub": "test-user-123",
            "role": "customer",
            "type": "access",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        "incorrect-secret-key",
        algorithm=settings.ALGORITHM,
    )

    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(token)


def test_refresh_token_type_is_rejected():
    token = jwt.encode(
        {
            "sub": "test-user-123",
            "role": "customer",
            "type": "refresh",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)


def test_malformed_token_is_rejected():
    with pytest.raises(jwt.DecodeError):
        decode_access_token("this-is-not-a-valid-jwt")
