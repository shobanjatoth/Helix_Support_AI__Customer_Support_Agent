
import uuid
from unittest.mock import Mock

import pytest

from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.models.chat_session import ChatSession
from app.models.chat_message import ChatMessage


def create_test_user(db_session, role="customer"):
    user = User(
        email=f"{uuid.uuid4().hex}@example.com",
        password_hash=hash_password("TestPassword123!"),
        role=role,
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


def create_test_session(db_session, user, title="New Conversation"):
    session = ChatSession(
        user_id=user.id,
        title=title,
    )

    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    return session


def mock_ai_result():
    return {
        "answer": "Your order is being processed.",
        "provider": "groq",
        "model": "openai/gpt-oss-120b",
        "sources": [
            {
                "document": "delivery_policy.pdf",
                "score": 0.95,
            }
        ],
        "retrieved_chunks": 5,
    }


# --------------------------------------------------
# CREATE CHAT SESSION
# --------------------------------------------------

def test_create_chat_session(client, db_session):
    user = create_test_user(db_session)
    authenticate(client, user)

    response = client.post(
        "/api/v1/chat/sessions",
        json={"title": "Order Support"},
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Order Support"
    assert data["status"] == "active"
    assert data["id"] is not None

    session = db_session.get(ChatSession, uuid.UUID(data["id"]))

    assert session is not None
    assert session.user_id == user.id


def test_create_chat_session_unauthenticated(client):
    response = client.post(
        "/api/v1/chat/sessions",
        json={"title": "Order Support"},
    )

    assert response.status_code == 401


# --------------------------------------------------
# LIST CHAT SESSIONS
# --------------------------------------------------

def test_list_chat_sessions_returns_only_current_users_sessions(
    client,
    db_session,
):
    user = create_test_user(db_session)
    another_user = create_test_user(db_session)

    own_session = create_test_session(
        db_session,
        user,
        "My Conversation",
    )

    create_test_session(
        db_session,
        another_user,
        "Another User Conversation",
    )

    authenticate(client, user)

    response = client.get("/api/v1/chat/sessions")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == str(own_session.id)
    assert data[0]["title"] == "My Conversation"


def test_list_chat_sessions_unauthenticated(client):
    response = client.get("/api/v1/chat/sessions")

    assert response.status_code == 401


# --------------------------------------------------
# GET CHAT MESSAGES
# --------------------------------------------------

def test_get_chat_messages(client, db_session):
    user = create_test_user(db_session)
    session = create_test_session(db_session, user)

    customer_message = ChatMessage(
        session_id=session.id,
        role="customer",
        content="Where is my order?",
    )

    assistant_message = ChatMessage(
        session_id=session.id,
        role="assistant",
        content="Your order is being processed.",
        provider="groq",
        model="test-model",
        sources=[],
    )

    db_session.add_all([customer_message, assistant_message])
    db_session.commit()

    authenticate(client, user)

    response = client.get(
        f"/api/v1/chat/sessions/{session.id}/messages"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert data[0]["role"] == "customer"
    assert data[0]["content"] == "Where is my order?"
    assert data[1]["role"] == "assistant"
    assert data[1]["provider"] == "groq"


def test_get_chat_messages_for_another_users_session_returns_404(
    client,
    db_session,
):
    user = create_test_user(db_session)
    another_user = create_test_user(db_session)

    session = create_test_session(db_session, another_user)

    authenticate(client, user)

    response = client.get(
        f"/api/v1/chat/sessions/{session.id}/messages"
    )

    assert response.status_code == 404


def test_get_messages_for_nonexistent_session_returns_404(
    client,
    db_session,
):
    user = create_test_user(db_session)
    authenticate(client, user)

    response = client.get(
        f"/api/v1/chat/sessions/{uuid.uuid4()}/messages"
    )

    assert response.status_code == 404


def test_get_chat_messages_unauthenticated(client, db_session):
    user = create_test_user(db_session)
    session = create_test_session(db_session, user)

    response = client.get(
        f"/api/v1/chat/sessions/{session.id}/messages"
    )

    assert response.status_code == 401


# --------------------------------------------------
# SEND CHAT MESSAGE
# --------------------------------------------------

def test_send_chat_message_success(
    client,
    db_session,
    monkeypatch,
):
    user = create_test_user(db_session)
    session = create_test_session(db_session, user)

    mock_agent = Mock(return_value=mock_ai_result())

    monkeypatch.setattr(
        "app.services.chat_service.run_support_agent",
        mock_agent,
    )

    authenticate(client, user)

    response = client.post(
        f"/api/v1/chat/sessions/{session.id}/messages",
        json={"content": "Where is my order?"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["customer_message"]["role"] == "customer"
    assert data["customer_message"]["content"] == "Where is my order?"

    assert data["assistant_message"]["role"] == "assistant"
    assert data["assistant_message"]["content"] == (
        "Your order is being processed."
    )

    assert data["assistant_message"]["provider"] == "groq"
    assert data["assistant_message"]["model"] == "openai/gpt-oss-120b"

    assert data["assistant_message"]["sources"][0]["document"] == (
        "delivery_policy.pdf"
    )

    assert data["retrieved_chunks"] == 5

    mock_agent.assert_called_once_with(
        query="Where is my order?",
        user_id=str(user.id),
        session_id=str(session.id),
    )

    messages = (
        db_session.query(ChatMessage)
        .filter(ChatMessage.session_id == session.id)
        .all()
    )

    assert len(messages) == 2

    updated_session = db_session.get(ChatSession, session.id)

    assert updated_session.title == "Where is my order?"


def test_send_message_to_another_users_session_returns_404(
    client,
    db_session,
    monkeypatch,
):
    user = create_test_user(db_session)
    another_user = create_test_user(db_session)

    session = create_test_session(db_session, another_user)

    mock_agent = Mock(return_value=mock_ai_result())

    monkeypatch.setattr(
        "app.services.chat_service.run_support_agent",
        mock_agent,
    )

    authenticate(client, user)

    response = client.post(
        f"/api/v1/chat/sessions/{session.id}/messages",
        json={"content": "Where is my order?"},
    )

    assert response.status_code == 404
    mock_agent.assert_not_called()


def test_send_message_to_nonexistent_session_returns_404(
    client,
    db_session,
    monkeypatch,
):
    user = create_test_user(db_session)

    mock_agent = Mock(return_value=mock_ai_result())

    monkeypatch.setattr(
        "app.services.chat_service.run_support_agent",
        mock_agent,
    )

    authenticate(client, user)

    response = client.post(
        f"/api/v1/chat/sessions/{uuid.uuid4()}/messages",
        json={"content": "Where is my order?"},
    )

    assert response.status_code == 404
    mock_agent.assert_not_called()


def test_send_empty_message_returns_422(client, db_session):
    user = create_test_user(db_session)
    session = create_test_session(db_session, user)

    authenticate(client, user)

    response = client.post(
        f"/api/v1/chat/sessions/{session.id}/messages",
        json={"content": ""},
    )

    assert response.status_code == 422


def test_send_whitespace_message_returns_422(
    client,
    db_session,
    monkeypatch,
):
    user = create_test_user(db_session)
    session = create_test_session(db_session, user)

    mock_agent = Mock(return_value=mock_ai_result())

    monkeypatch.setattr(
        "app.services.chat_service.run_support_agent",
        mock_agent,
    )

    authenticate(client, user)

    response = client.post(
        f"/api/v1/chat/sessions/{session.id}/messages",
        json={"content": "   "},
    )

    assert response.status_code == 422
    mock_agent.assert_not_called()


def test_send_message_ai_failure_returns_502(
    client,
    db_session,
    monkeypatch,
):
    user = create_test_user(db_session)
    session = create_test_session(db_session, user)

    mock_agent = Mock(
        side_effect=RuntimeError("AI provider unavailable")
    )

    monkeypatch.setattr(
        "app.services.chat_service.run_support_agent",
        mock_agent,
    )

    authenticate(client, user)

    response = client.post(
        f"/api/v1/chat/sessions/{session.id}/messages",
        json={"content": "Where is my order?"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "The support AI is temporarily unavailable. Please try again."
    )


def test_send_chat_message_unauthenticated(client, db_session):
    user = create_test_user(db_session)
    session = create_test_session(db_session, user)

    response = client.post(
        f"/api/v1/chat/sessions/{session.id}/messages",
        json={"content": "Where is my order?"},
    )

    assert response.status_code == 401
