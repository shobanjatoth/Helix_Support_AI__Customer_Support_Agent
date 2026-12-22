
# from datetime import datetime
# from uuid import UUID

# from pydantic import BaseModel, ConfigDict, Field


# class TicketCreate(BaseModel):
#     subject: str = Field(min_length=3, max_length=255)
#     description: str = Field(min_length=10, max_length=5000)
#     category: str = Field(default="general", max_length=50)
#     priority: str = Field(default="normal")
#     order_id: UUID | None = None
#     chat_session_id: UUID | None = None


# class TicketResponse(BaseModel):
#     id: UUID
#     ticket_number: str
#     customer_id: UUID
#     assigned_agent_id: UUID | None
#     order_id: UUID | None
#     chat_session_id: UUID | None
#     subject: str
#     description: str
#     category: str
#     priority: str
#     status: str
#     source: str
#     resolution: str | None
#     created_at: datetime
#     updated_at: datetime
#     closed_at: datetime | None

#     model_config = ConfigDict(from_attributes=True)


# class TicketUpdate(BaseModel):
#     status: str | None = None
#     priority: str | None = None
#     resolution: str | None = Field(default=None, max_length=5000)
#     assigned_agent_id: UUID | None = None







from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TicketCreate(BaseModel):
    subject: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=10, max_length=5000)
    category: str = Field(default="general", max_length=50)
    priority: Literal["low", "normal", "high", "urgent"] = "normal"
    order_id: UUID | None = None
    chat_session_id: UUID | None = None


class TicketResponse(BaseModel):
    id: UUID
    ticket_number: str
    customer_id: UUID
    assigned_agent_id: UUID | None
    order_id: UUID | None
    chat_session_id: UUID | None
    subject: str
    description: str
    category: str
    priority: str
    status: str
    source: str
    resolution: str | None
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class TicketUpdate(BaseModel):
    status: Literal[
        "open",
        "in_progress",
        "waiting_on_customer",
        "resolved",
        "closed",
    ] | None = None

    priority: Literal[
        "low",
        "normal",
        "high",
        "urgent",
    ] | None = None

    resolution: str | None = Field(
        default=None,
        max_length=5000,
    )

    assigned_agent_id: UUID | None = None

