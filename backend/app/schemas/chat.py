
import uuid

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ChatSessionCreate(BaseModel):
    title: str = Field(
        default="New Conversation",
        max_length=255,
    )


class ChatSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    status: str
    created_at: datetime
    updated_at: datetime


class ChatMessageCreate(BaseModel):
    content: str = Field(
        min_length=1,
        max_length=5000,
    )


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    role: str
    content: str
    provider: str | None = None
    model: str | None = None
    sources: list | None = None
    created_at: datetime
    


class ChatSendResponse(BaseModel):
    customer_message: ChatMessageResponse
    assistant_message: ChatMessageResponse
    retrieved_chunks: int

