
import uuid

from sqlalchemy import select

from app.models.chat_message import ChatMessage
from app.models.chat_session import ChatSession


def test_customer_signup_login_profile_and_chat_workflow(
    client,
    db_session,
    monkeypatch,
):
    email = f"{uuid.uuid4().hex}@example.com"
    password = "TestPassword@123"

    # 1. Customer signup
    signup_response = client.post(
        "/api/v1/auth/signup",
        json={
            "email": email,
            "password": password,
            "full_name": "E2E Test Customer",
            "phone": "9876543210",
        },
    )

    assert signup_response.status_code == 201
    assert signup_response.json()["user"]["email"] == email

    # 2. Customer login
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert login_response.status_code == 200
    assert client.cookies.get("access_token") is not None
    assert client.cookies.get("refresh_token") is not None

    # 3. Retrieve customer profile
    profile_response = client.get(
        "/api/v1/customers/profile"
    )

    assert profile_response.status_code == 200
    assert profile_response.json()["full_name"] == "E2E Test Customer"

    # 4. Create chat session
    chat_response = client.post(
        "/api/v1/chat/sessions",
        json={"title": "E2E Customer Support Test"},
    )

    assert chat_response.status_code == 201

    session_id = chat_response.json()["id"]

    # 5. Mock the AI agent
    def mock_support_agent(query, user_id, session_id):
        return {
            "answer": "Your order is being processed.",
            "provider": "mock",
            "model": "mock-model",
            "sources": [],
            "retrieved_chunks": 0,
        }

    monkeypatch.setattr(
        "app.services.chat_service.run_support_agent",
        mock_support_agent,
    )

    # 6. Send customer message
    message_response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        json={
            "content": "What is the status of my order?"
        },
    )

    assert message_response.status_code == 200

    message_data = message_response.json()

    assert (
        message_data["assistant_message"]["content"]
        == "Your order is being processed."
    )
    assert message_data["retrieved_chunks"] == 0

    # 7. Verify database persistence
    chat_session = db_session.scalar(
        select(ChatSession).where(
            ChatSession.id == uuid.UUID(session_id)
        )
    )

    assert chat_session is not None

    messages = db_session.scalars(
        select(ChatMessage)
        .where(ChatMessage.session_id == chat_session.id)
        .order_by(ChatMessage.created_at.asc())
    ).all()

    assert len(messages) == 2

    assert messages[0].role == "customer"
    assert messages[0].content == "What is the status of my order?"

    assert messages[1].role == "assistant"
    assert messages[1].content == "Your order is being processed."
