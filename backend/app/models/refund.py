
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


# class Refund(Base):
#     __tablename__ = "refunds"

#     __table_args__ = (
#         CheckConstraint(
#             "amount > 0",
#             name="check_refund_amount_positive",
#         ),
#         CheckConstraint(
#             "status IN ('requested', 'approved', 'rejected', "
#             "'processing', 'completed', 'failed')",
#             name="check_refund_status",
#         ),
#     )

#     id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         primary_key=True,
#         default=uuid.uuid4,
#     )

#     order_id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         ForeignKey("orders.id", ondelete="RESTRICT"),
#         nullable=False,
#         index=True,
#     )

#     amount: Mapped[Decimal] = mapped_column(
#         Numeric(12, 2),
#         nullable=False,
#     )

#     reason: Mapped[str] = mapped_column(
#         Text,
#         nullable=False,
#     )

#     status: Mapped[str] = mapped_column(
#         String(30),
#         default="requested",
#         nullable=False,
#     )

#     transaction_reference: Mapped[str | None] = mapped_column(
#         String(150),
#         unique=True,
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

#     order = relationship(
#         "Order",
#         back_populates="refunds",
#     )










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


# class Refund(Base):
#     __tablename__ = "refunds"

#     __table_args__ = (
#         CheckConstraint(
#             "amount > 0",
#             name="check_refund_amount_positive",
#         ),
#         CheckConstraint(
#             "status IN ('requested', 'approved', 'rejected', "
#             "'processing', 'completed', 'failed')",
#             name="check_refund_status",
#         ),
#     )

#     id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         primary_key=True,
#         default=uuid.uuid4,
#     )

#     order_id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         ForeignKey("orders.id", ondelete="RESTRICT"),
#         nullable=False,
#         index=True,
#     )

#     amount: Mapped[Decimal] = mapped_column(
#         Numeric(12, 2),
#         nullable=False,
#     )

#     reason: Mapped[str] = mapped_column(
#         Text,
#         nullable=False,
#     )

#     status: Mapped[str] = mapped_column(
#         String(30),
#         default="requested",
#         nullable=False,
#     )

#     transaction_reference: Mapped[str | None] = mapped_column(
#         String(150),
#         unique=True,
#         nullable=True,
#     )

#     # Human-in-the-loop review information
#     reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
#         UUID(as_uuid=True),
#         ForeignKey("users.id", ondelete="SET NULL"),
#         nullable=True,
#         index=True,
#     )

#     reviewed_at: Mapped[datetime | None] = mapped_column(
#         DateTime(timezone=True),
#         nullable=True,
#     )

#     decision_notes: Mapped[str | None] = mapped_column(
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

#     order = relationship(
#         "Order",
#         back_populates="refunds",
#     )

#     reviewer = relationship(
#         "User",
#         foreign_keys=[reviewed_by],
#     )












# import uuid

# from datetime import datetime
# from decimal import Decimal

# from sqlalchemy import (
#     CheckConstraint,
#     DateTime,
#     ForeignKey,
#     Integer,
#     Numeric,
#     String,
#     Text,
#     func,
# )
# from sqlalchemy.dialects.postgresql import UUID
# from sqlalchemy.orm import Mapped, mapped_column, relationship

# from app.models.base import Base


# class Refund(Base):
#     __tablename__ = "refunds"

#     __table_args__ = (
#         CheckConstraint(
#             "amount > 0",
#             name="check_refund_amount_positive",
#         ),
#         CheckConstraint(
#             "quantity IS NULL OR quantity > 0",
#             name="check_refund_quantity_positive",
#         ),
#         CheckConstraint(
#             "status IN ('requested', 'approved', 'rejected', "
#             "'processing', 'completed', 'failed')",
#             name="check_refund_status",
#         ),
#     )

#     id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         primary_key=True,
#         default=uuid.uuid4,
#     )

#     order_id: Mapped[uuid.UUID] = mapped_column(
#         UUID(as_uuid=True),
#         ForeignKey("orders.id", ondelete="RESTRICT"),
#         nullable=False,
#         index=True,
#     )

#     order_item_id: Mapped[uuid.UUID | None] = mapped_column(
#         UUID(as_uuid=True),
#         ForeignKey("order_items.id", ondelete="RESTRICT"),
#         nullable=True,
#         index=True,
#     )

#     quantity: Mapped[int | None] = mapped_column(
#         Integer,
#         nullable=True,
#     )

#     amount: Mapped[Decimal] = mapped_column(
#         Numeric(12, 2),
#         nullable=False,
#     )

#     reason: Mapped[str] = mapped_column(
#         Text,
#         nullable=False,
#     )

#     status: Mapped[str] = mapped_column(
#         String(30),
#         default="requested",
#         nullable=False,
#     )

#     transaction_reference: Mapped[str | None] = mapped_column(
#         String(150),
#         unique=True,
#         nullable=True,
#     )

#     assigned_agent_id: Mapped[uuid.UUID | None] = mapped_column(
#         UUID(as_uuid=True),
#         ForeignKey("users.id", ondelete="SET NULL"),
#         nullable=True,
#         index=True,
#     )

#     reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
#         UUID(as_uuid=True),
#         ForeignKey("users.id", ondelete="SET NULL"),
#         nullable=True,
#         index=True,
#     )

#     reviewed_at: Mapped[datetime | None] = mapped_column(
#         DateTime(timezone=True),
#         nullable=True,
#     )

#     decision_notes: Mapped[str | None] = mapped_column(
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

#     order = relationship(
#         "Order",
#         back_populates="refunds",
#     )

#     order_item = relationship("OrderItem")

#     assigned_agent = relationship(
#         "User",
#         foreign_keys=[assigned_agent_id],
#     )

#     reviewer = relationship(
#         "User",
#         foreign_keys=[reviewed_by],
#     )










import uuid

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Refund(Base):
    __tablename__ = "refunds"

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="check_refund_amount_positive",
        ),
        CheckConstraint(
            "quantity IS NULL OR quantity > 0",
            name="check_refund_quantity_positive",
        ),
        CheckConstraint(
            "status IN ('requested', 'approved', 'rejected', "
            "'processing', 'completed', 'failed')",
            name="check_refund_status",
        ),
        CheckConstraint(
            "(order_item_id IS NULL AND quantity IS NULL) OR "
            "(order_item_id IS NOT NULL AND quantity IS NOT NULL)",
            name="check_refund_item_quantity_pair",
        ),
        Index(
            "uq_refunds_pending_order_item",
            "order_item_id",
            unique=True,
            postgresql_where=text(
                "status = 'requested' AND order_item_id IS NOT NULL"
            ),
            sqlite_where=text(
                "status = 'requested' AND order_item_id IS NOT NULL"
            ),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    order_item_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("order_items.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    quantity: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="requested",
        nullable=False,
    )

    transaction_reference: Mapped[str | None] = mapped_column(
        String(150),
        unique=True,
        nullable=True,
    )

    assigned_agent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    decision_notes: Mapped[str | None] = mapped_column(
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

    # Relationships

    order = relationship(
        "Order",
        back_populates="refunds",
    )

    order_item = relationship(
        "OrderItem",
    )

    assigned_agent = relationship(
        "User",
        foreign_keys=[assigned_agent_id],
    )

    reviewer = relationship(
        "User",
        foreign_keys=[reviewed_by],
    )
