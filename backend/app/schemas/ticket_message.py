
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TicketMessageCreate(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=5000,
    )


class TicketMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ticket_id: UUID
    sender_id: UUID
    message: str
    created_at: datetime
