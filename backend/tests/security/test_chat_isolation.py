import uuid

from app.core.security import hash_password, create_access_token
from app.models.user import User


def create_test_user(db_session):
    user = User(
        email=f"{uuid.uuid4().hex}@example.com",
        password_hash=hash_password("TestPassword123!"),
        role="customer",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def authenticate(client, user):
    token = create_access_token(
        user_id=str(user.id),
        role=user.role,
    )
    client.cookies.set("access_token", token)


def create_customer_session(client):
    response = client.post(
        "/api/v1/chat/sessions",
        json={"title": "Private customer session"},
    )

    assert response.status_code == 201
    return response.json()["id"]


def test_customer_cannot_read_another_customers_chat(
    client,
    db_session,
):
    customer_a = create_test_user(db_session)
    customer_b = create_test_user(db_session)

    authenticate(client, customer_b)
    session_id = create_customer_session(client)

    authenticate(client, customer_a)

    response = client.get(
        f"/api/v1/chat/sessions/{session_id}/messages"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Chat session not found"


def test_customer_cannot_send_message_to_another_customers_chat(
    client,
    db_session,
):
    customer_a = create_test_user(db_session)
    customer_b = create_test_user(db_session)

    authenticate(client, customer_b)
    session_id = create_customer_session(client)

    authenticate(client, customer_a)

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        json={"content": "Unauthorized message"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Chat session not found"