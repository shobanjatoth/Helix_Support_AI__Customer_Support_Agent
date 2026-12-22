
from pydantic import BaseModel, Field
from uuid import UUID


class CustomerProfileResponse(BaseModel):
    id: UUID
    user_id: UUID
    full_name: str
    phone: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None
    country: str | None = None

    model_config = {
        "from_attributes": True,
    }


class CustomerProfileUpdate(BaseModel):
    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    phone: str | None = Field(
        default=None,
        max_length=20,
    )

    address: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None
    country: str | None = None
