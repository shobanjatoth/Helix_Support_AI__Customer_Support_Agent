from sqlalchemy import select

from app.models.user import User
from app.models.customer_profile import CustomerProfile
from app.models.refresh_token import RefreshToken


SIGNUP_DATA = {
    "email": "testcustomer@example.com",
    "password": "TestPassword@123",
    "full_name": "Test Customer",
    "phone": "9876543210",
}


def test_customer_signup(client, db_session):
    response = client.post(
        "/api/v1/auth/signup",
        json=SIGNUP_DATA,
    )

    assert response.status_code == 201
    assert response.json()["user"]["email"] == SIGNUP_DATA["email"]
    assert response.json()["user"]["role"] == "customer"

    user = db_session.scalar(
        select(User).where(User.email == SIGNUP_DATA["email"])
    )

    assert user is not None
    assert user.password_hash != SIGNUP_DATA["password"]

    profile = db_session.scalar(
        select(CustomerProfile).where(
            CustomerProfile.user_id == user.id
        )
    )

    assert profile is not None
    assert profile.full_name == SIGNUP_DATA["full_name"]


def test_duplicate_signup(client):
    client.post("/api/v1/auth/signup", json=SIGNUP_DATA)

    response = client.post(
        "/api/v1/auth/signup",
        json=SIGNUP_DATA,
    )

    assert response.status_code == 409


def test_login_with_valid_credentials(client):
    client.post("/api/v1/auth/signup", json=SIGNUP_DATA)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": SIGNUP_DATA["email"],
            "password": SIGNUP_DATA["password"],
        },
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Login successful"
    assert "access_token" in response.cookies
    assert "refresh_token" in response.cookies


def test_login_with_invalid_password(client):
    client.post("/api/v1/auth/signup", json=SIGNUP_DATA)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": SIGNUP_DATA["email"],
            "password": "WrongPassword@123",
        },
    )

    assert response.status_code == 401


def test_login_with_unknown_email(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "TestPassword@123",
        },
    )

    assert response.status_code == 401


def test_authenticated_user_profile(client):
    client.post("/api/v1/auth/signup", json=SIGNUP_DATA)

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == SIGNUP_DATA["email"]
    assert response.json()["role"] == "customer"


def test_profile_without_authentication(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_refresh_token_rotation(client, db_session):
    client.post("/api/v1/auth/signup", json=SIGNUP_DATA)

    old_refresh_token = client.cookies.get("refresh_token")
    assert old_refresh_token is not None

    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 200
    assert response.json()["message"] == "Token refreshed successfully"

    new_refresh_token = client.cookies.get("refresh_token")

    assert new_refresh_token is not None
    assert new_refresh_token != old_refresh_token

    old_record = db_session.scalar(
        select(RefreshToken).where(
            RefreshToken.user_id
            == db_session.scalar(
                select(User.id).where(
                    User.email == SIGNUP_DATA["email"]
                )
            )
        ).where(
            RefreshToken.revoked_at.is_not(None)
        )
    )

    assert old_record is not None


def test_refresh_without_token(client):
    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 401


def test_logout_revokes_refresh_token(client, db_session):
    client.post("/api/v1/auth/signup", json=SIGNUP_DATA)

    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 200
    assert response.json()["message"] == "Logout successful"

    user = db_session.scalar(
        select(User).where(User.email == SIGNUP_DATA["email"])
    )

    tokens = db_session.scalars(
        select(RefreshToken).where(
            RefreshToken.user_id == user.id
        )
    ).all()

    assert len(tokens) == 1
    assert tokens[0].revoked_at is not None
