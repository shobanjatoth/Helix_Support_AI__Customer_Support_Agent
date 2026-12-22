
# import uuid

# from datetime import datetime
# from decimal import Decimal

# from pydantic import BaseModel, ConfigDict, Field


# class ProductCreate(BaseModel):
#     sku: str = Field(min_length=1, max_length=100)
#     name: str = Field(min_length=1, max_length=255)
#     description: str | None = None
#     category: str | None = Field(default=None, max_length=100)
#     brand: str | None = Field(default=None, max_length=100)
#     price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
#     stock_quantity: int = Field(default=0, ge=0)


# class ProductUpdate(BaseModel):
#     sku: str | None = Field(default=None, min_length=1, max_length=100)
#     name: str | None = Field(default=None, min_length=1, max_length=255)
#     description: str | None = None
#     category: str | None = Field(default=None, max_length=100)
#     brand: str | None = Field(default=None, max_length=100)
#     price: Decimal | None = Field(
#         default=None,
#         ge=0,
#         max_digits=12,
#         decimal_places=2,
#     )
#     stock_quantity: int | None = Field(default=None, ge=0)


# class ProductResponse(BaseModel):
#     model_config = ConfigDict(from_attributes=True)

#     id: uuid.UUID
#     sku: str
#     name: str
#     description: str | None
#     category: str | None
#     brand: str | None
#     price: Decimal
#     stock_quantity: int
#     is_active: bool
#     created_at: datetime
#     updated_at: datetime








from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProductCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    category: str | None = Field(default=None, max_length=100)
    brand: str | None = Field(default=None, max_length=100)
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    stock_quantity: int = Field(default=0, ge=0)


class ProductUpdate(BaseModel):
    # All fields are optional so PUT can update selected fields.
    sku: str | None = Field(default=None, min_length=1, max_length=100)
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    category: str | None = Field(default=None, max_length=100)
    brand: str | None = Field(default=None, max_length=100)
    price: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2,
    )
    stock_quantity: int | None = Field(default=None, ge=0)
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_non_nullable_fields(self):
        non_nullable_fields = {
            "sku",
            "name",
            "price",
            "stock_quantity",
            "is_active",
        }

        for field in non_nullable_fields:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")

        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        return self


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sku: str
    name: str
    description: str | None
    category: str | None
    brand: str | None
    price: Decimal
    stock_quantity: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
