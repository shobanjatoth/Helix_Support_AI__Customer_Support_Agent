
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.chat import (
    ChatSessionCreate,
    ChatSessionResponse,
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSendResponse,
)
from app.services.chat_service import (
    create_chat_session,
    get_user_chat_sessions,
    get_user_chat_session,
    get_chat_messages,
    send_chat_message,
)


router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)


@router.post(
    "/sessions",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_chat_session_endpoint(
    data: ChatSessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_chat_session(
        db=db,
        current_user=current_user,
        title=data.title,
    )


@router.get(
    "/sessions",
    response_model=list[ChatSessionResponse],
)
def list_chat_sessions_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_user_chat_sessions(
        db=db,
        current_user=current_user,
    )


@router.get(
    "/sessions/{session_id}/messages",
    response_model=list[ChatMessageResponse],
)
def get_chat_messages_endpoint(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat_session = get_user_chat_session(
        db=db,
        current_user=current_user,
        session_id=session_id,
    )

    if not chat_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found",
        )

    return get_chat_messages(
        db=db,
        chat_session=chat_session,
    )


@router.post(
    "/sessions/{session_id}/messages",
    response_model=ChatSendResponse,
)
def send_chat_message_endpoint(
    session_id: uuid.UUID,
    data: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return send_chat_message(
            db=db,
            current_user=current_user,
            session_id=session_id,
            content=data.content,
        )

    except ValueError as exc:
        if str(exc) == "Chat session not found.":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found",
            ) from exc

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The support AI is temporarily unavailable. Please try again.",
        ) from exc
