
# import uuid

# from datetime import datetime
# from decimal import Decimal

# from sqlalchemy import (
#     CheckConstraint,
#     DateTime,
#     ForeignKey,
#     Numeric,
#     String,
#     Text,
#     func,
# )
# from sqlalchemy.dialects.postgresql import UUID
# from sqlalchemy.orm import Mapped, mapped_column, relationship

# from app.models.base import Base


# class Order(Base):
#     __tablename__ = "orders"

#     __table_args__ = (
#         CheckConstraint(
#             "total_amount >= 0",
#             name="check_order_total_nonnegative",
#         ),
#         CheckConstraint(
#             "status IN ('pending', 'confirmed', 'processing', "
#             "'shipped', 'delivered', 'cancelled')",
#             name="check_order_status",
#         ),
#         CheckConstraint(
#             "payment_status IN ('pending', 'paid', 'failed', "
#             "'refunded', 'partially_refunded')",
#             name="check_order_payment_status",
#         ),
#     )

#     id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         primary_key=True,
#         default=uuid.uuid4,
#     )

#     order_number: Mapped[str] = mapped_column(
#         String(50),
#         unique=True,
#         nullable=False,
#         index=True,
#     )

#     user_id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         ForeignKey("users.id", ondelete="RESTRICT"),
#         nullable=False,
#         index=True,
#     )

#     status: Mapped[str] = mapped_column(
#         String(30),
#         default="pending",
#         nullable=False,
#     )

#     payment_status: Mapped[str] = mapped_column(
#         String(30),
#         default="pending",
#         nullable=False,
#     )

#     payment_method: Mapped[str | None] = mapped_column(
#         String(50),
#         nullable=True,
#     )

#     subtotal: Mapped[Decimal] = mapped_column(
#         Numeric(12, 2),
#         default=0,
#         nullable=False,
#     )

#     shipping_fee: Mapped[Decimal] = mapped_column(
#         Numeric(12, 2),
#         default=0,
#         nullable=False,
#     )

#     total_amount: Mapped[Decimal] = mapped_column(
#         Numeric(12, 2),
#         nullable=False,
#     )

#     shipping_address: Mapped[str] = mapped_column(
#         Text,
#         nullable=False,
#     )

#     shipping_city: Mapped[str] = mapped_column(
#         String(100),
#         nullable=False,
#     )

#     shipping_state: Mapped[str] = mapped_column(
#         String(100),
#         nullable=False,
#     )

#     shipping_postal_code: Mapped[str] = mapped_column(
#         String(20),
#         nullable=False,
#     )

#     shipping_country: Mapped[str] = mapped_column(
#         String(100),
#         nullable=False,
#     )

#     notes: Mapped[str | None] = mapped_column(
#         Text,
#         nullable=True,
#     )

#     created_at: Mapped[datetime] = mapped_column(
#         DateTime(timezone=True),
#         server_default=func.now(),
#         nullable=False,
#     )

#     updated_at: Mapped[datetime] = mapped_column(
#         DateTime(timezone=True),
#         server_default=func.now(),
#         onupdate=func.now(),
#         nullable=False,
#     )

#     user = relationship(
#         "User",
#         back_populates="orders",
#     )

#     items = relationship(
#         "OrderItem",
#         back_populates="order",
#         cascade="all, delete-orphan",
#     )

#     shipments = relationship(
#         "Shipment",
#         back_populates="order",
#     )

#     refunds = relationship(
#         "Refund",
#         back_populates="order",
#     )















import uuid

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Order(Base):
    __tablename__ = "orders"

    __table_args__ = (
        CheckConstraint(
            "subtotal >= 0",
            name="check_order_subtotal_nonnegative",
        ),
        CheckConstraint(
            "shipping_fee >= 0",
            name="check_order_shipping_fee_nonnegative",
        ),
        CheckConstraint(
            "total_amount >= 0",
            name="check_order_total_nonnegative",
        ),
        CheckConstraint(
            "status IN ('pending', 'confirmed', 'processing', "
            "'shipped', 'delivered', 'cancelled')",
            name="check_order_status",
        ),
        CheckConstraint(
            "payment_status IN ('pending', 'paid', 'failed', "
            "'refunded', 'partially_refunded')",
            name="check_order_payment_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    order_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False,
    )

    payment_status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False,
    )

    payment_method: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=0,
        nullable=False,
    )

    shipping_fee: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=0,
        nullable=False,
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    shipping_address: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    shipping_city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    shipping_state: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    shipping_postal_code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    shipping_country: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user = relationship(
        "User",
        back_populates="orders",
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )

    shipments = relationship(
        "Shipment",
        back_populates="order",
    )

    refunds = relationship(
        "Refund",
        back_populates="order",
    )
