















import uuid
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chat_session import ChatSession
from app.models.chat_message import ChatMessage
from app.models.user import User
# from app.services.llm_service import run_support_rag

from app.agents.graph import run_support_agent


def create_chat_session(
    db: Session,
    current_user: User,
    title: str = "New Conversation",
) -> ChatSession:
    """Create a chat session for the authenticated user."""

    session = ChatSession(
        user_id=current_user.id,
        title=title,
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return session


def get_user_chat_sessions(
    db: Session,
    current_user: User,
) -> list[ChatSession]:
    """Return only the authenticated user's chat sessions."""

    statement = (
        select(ChatSession)
        .where(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
    )

    return list(db.scalars(statement).all())


def get_user_chat_session(
    db: Session,
    current_user: User,
    session_id: uuid.UUID,
) -> ChatSession | None:
    """Find a chat session belonging to the authenticated user."""

    statement = select(ChatSession).where(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id,
    )

    return db.scalar(statement)


def get_chat_messages(
    db: Session,
    chat_session: ChatSession,
) -> list[ChatMessage]:
    """Return messages belonging to a chat session."""

    statement = (
        select(ChatMessage)
        .where(ChatMessage.session_id == chat_session.id)
        .order_by(ChatMessage.created_at.asc())
    )

    return list(db.scalars(statement).all())


def send_chat_message(
    db: Session,
    current_user: User,
    session_id: uuid.UUID,
    content: str,
) -> dict:
    """Save customer message, generate AI response, and save it."""

    chat_session = get_user_chat_session(
        db=db,
        current_user=current_user,
        session_id=session_id,
    )

    if not chat_session:
        raise ValueError("Chat session not found.")

    content = content.strip()

    if not content:
        raise ValueError("Message cannot be empty.")

    try:
        # Save customer message.
        customer_message = ChatMessage(
            session_id=chat_session.id,
            role="customer",
            content=content,
        )

        db.add(customer_message)
        db.commit()
        db.refresh(customer_message)

        # Generate AI response using the existing RAG pipeline.
        # ai_result = run_support_rag(content)
        ai_result = run_support_agent(
    query=content,
    user_id=str(current_user.id),
    session_id=str(chat_session.id),
)

        # Convert NumPy values into JSON-serializable Python values.
        safe_sources = json.loads(
            json.dumps(
                ai_result["sources"],
                default=lambda value: value.item(),
            )
        )

        # Save AI response.
        assistant_message = ChatMessage(
            session_id=chat_session.id,
            role="assistant",
            content=ai_result["answer"],
            provider=ai_result["provider"],
            model=ai_result["model"],
            sources=safe_sources,
        )

        # Automatically title the conversation using its first message.
        if chat_session.title == "New Conversation":
            chat_session.title = content[:60]

        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)

        return {
            "customer_message": customer_message,
            "assistant_message": assistant_message,
            "retrieved_chunks": ai_result["retrieved_chunks"],
        }

    except Exception:
        db.rollback()
        raise

