
# from datetime import datetime
# from decimal import Decimal
# from typing import Literal
# from uuid import UUID

# from pydantic import BaseModel, ConfigDict, Field


# class RefundReviewDecision(BaseModel):
#     status: Literal["approved", "rejected"]

#     decision_notes: str = Field(
#         min_length=5,
#         max_length=2000,
#     )


# class RefundResponse(BaseModel):
#     id: UUID
#     order_id: UUID
#     amount: Decimal
#     reason: str
#     status: str
#     transaction_reference: str | None

#     reviewed_by: UUID | None
#     reviewed_at: datetime | None
#     decision_notes: str | None

#     created_at: datetime
#     updated_at: datetime

#     model_config = ConfigDict(from_attributes=True)






from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RefundRequestCreate(BaseModel):
    order_number: str = Field(
        min_length=1,
        max_length=50,
    )

    order_item_id: UUID

    quantity: int = Field(
        gt=0,
    )

    reason: str = Field(
        min_length=10,
        max_length=2000,
    )


class RefundReviewDecision(BaseModel):
    status: Literal["approved", "rejected"]

    decision_notes: str = Field(
        min_length=5,
        max_length=2000,
    )


class RefundResponse(BaseModel):
    id: UUID
    order_id: UUID
    order_item_id: UUID | None
    quantity: int | None
    amount: Decimal
    reason: str
    status: str
    transaction_reference: str | None

    assigned_agent_id: UUID | None
    reviewed_by: UUID | None
    reviewed_at: datetime | None
    decision_notes: str | None

    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
