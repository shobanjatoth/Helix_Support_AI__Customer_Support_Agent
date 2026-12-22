
# from datetime import datetime, timezone
# from uuid import UUID

# from sqlalchemy import select
# from sqlalchemy.orm import Session

# from app.models.refund import Refund
# from app.models.user import User


# def review_refund(
#     db: Session,
#     refund_id: UUID,
#     reviewer: User,
#     decision: str,
#     decision_notes: str,
# ) -> Refund:
#     """
#     Approve or reject a pending refund through human review.

#     Only active support agents and admins can review refunds.
#     AI agents cannot perform this operation.
#     """

#     # Validate reviewer permissions.
#     if (
#         reviewer.role not in ("support_agent", "admin")
#         or not reviewer.is_active
#     ):
#         raise PermissionError(
#             "Only active support agents and admins can review refunds."
#         )

#     # Validate decision.
#     if decision not in ("approved", "rejected"):
#         raise ValueError(
#             "Decision must be either approved or rejected."
#         )

#     # Validate decision notes.
#     decision_notes = decision_notes.strip()

#     if len(decision_notes) < 5:
#         raise ValueError(
#             "Decision notes must contain at least 5 characters."
#         )

#     if len(decision_notes) > 2000:
#         raise ValueError(
#             "Decision notes cannot exceed 2000 characters."
#         )

#     try:
#         # Lock the refund row to prevent concurrent decisions.
#         statement = (
#             select(Refund)
#             .where(Refund.id == refund_id)
#             .with_for_update()
#         )

#         refund = db.scalar(statement)

#         if refund is None:
#             raise LookupError("Refund not found.")

#         # Only pending requests can be reviewed.
#         if refund.status != "requested":
#             raise ValueError(
#                 f"This refund cannot be reviewed because its "
#                 f"current status is '{refund.status}'."
#             )

#         # Record the human decision.
#         refund.status = decision
#         refund.reviewed_by = reviewer.id
#         refund.reviewed_at = datetime.now(timezone.utc)
#         refund.decision_notes = decision_notes

#         db.commit()
#         db.refresh(refund)

#         return refund

#     except Exception:
#         db.rollback()
#         raise













# from datetime import datetime, timezone
# from decimal import Decimal
# from uuid import UUID

# from sqlalchemy import func, select
# from sqlalchemy.orm import Session

# from app.models.order import Order
# from app.models.refund import Refund
# from app.models.ticket import Ticket
# from app.models.user import User


# RETURN_WINDOW_DAYS = 7

# ACTIVE_TICKET_STATUSES = (
#     "open",
#     "in_progress",
#     "waiting_on_customer",
# )

# ELIGIBLE_REASONS = (
#     "damaged",
#     "defective",
#     "incorrect item",
#     "wrong item",
#     "missing component",
#     "missing accessory",
#     "different from description",
# )

# CHANGE_OF_MIND_TERMS = (
#     "change of mind",
#     "changed my mind",
#     "don't want",
#     "do not want",
#     "no longer need",
# )


# def get_least_loaded_refund_agent(db: Session) -> User | None:
#     """Select an active agent using tickets and pending refunds."""

#     ticket_counts = (
#         select(
#             Ticket.assigned_agent_id.label("agent_id"),
#             func.count(Ticket.id).label("ticket_count"),
#         )
#         .where(
#             Ticket.status.in_(ACTIVE_TICKET_STATUSES),
#             Ticket.assigned_agent_id.is_not(None),
#         )
#         .group_by(Ticket.assigned_agent_id)
#         .subquery()
#     )

#     refund_counts = (
#         select(
#             Refund.assigned_agent_id.label("agent_id"),
#             func.count(Refund.id).label("refund_count"),
#         )
#         .where(
#             Refund.status == "requested",
#             Refund.assigned_agent_id.is_not(None),
#         )
#         .group_by(Refund.assigned_agent_id)
#         .subquery()
#     )

#     workload = (
#         func.coalesce(ticket_counts.c.ticket_count, 0)
#         + func.coalesce(refund_counts.c.refund_count, 0)
#     )

#     statement = (
#         select(User)
#         .outerjoin(
#             ticket_counts,
#             ticket_counts.c.agent_id == User.id,
#         )
#         .outerjoin(
#             refund_counts,
#             refund_counts.c.agent_id == User.id,
#         )
#         .where(
#             User.role == "support_agent",
#             User.is_active.is_(True),
#         )
#         .order_by(workload.asc(), User.created_at.asc())
#         .limit(1)
#     )

#     return db.scalar(statement)


# def assign_refund_to_agent(db: Session, refund: Refund) -> Refund:
#     """Assign a refund to the least-loaded active support agent."""

#     agent = get_least_loaded_refund_agent(db)

#     refund.assigned_agent_id = agent.id if agent else None

#     db.flush()
#     return refund


# def create_refund_request(
#     db: Session,
#     customer: User,
#     order_number: str,
#     reason: str,
# ) -> Refund:
#     """
#     Create a customer refund request.

#     The customer must own the order.
#     The request remains pending human review.
#     No payment transaction is executed.
#     """

#     if customer.role != "customer" or not customer.is_active:
#         raise PermissionError("Only active customers can request refunds.")

#     order_number = order_number.strip()
#     reason = reason.strip()

#     if not order_number:
#         raise ValueError("Order number is required.")

#     if len(reason) < 10 or len(reason) > 2000:
#         raise ValueError("Refund reason must contain 10 to 2000 characters.")

#     try:
#         # Lock the order to protect against concurrent requests.
#         statement = (
#             select(Order)
#             .where(
#                 Order.order_number == order_number,
#                 Order.user_id == customer.id,
#             )
#             .with_for_update()
#         )

#         order = db.scalar(statement)

#         if order is None:
#             raise LookupError(
#                 "Order was not found or does not belong to this customer."
#             )

#         # Only paid orders can enter the normal refund workflow.
#         if order.payment_status not in ("paid", "partially_refunded"):
#             raise ValueError(
#                 "Only paid orders can be submitted for refund review."
#             )

#         # Require verified delivery information.
#         delivered_shipments = [
#             shipment
#             for shipment in order.shipments
#             if shipment.status == "delivered"
#             and shipment.delivered_at is not None
#         ]

#         if not delivered_shipments:
#             raise ValueError(
#                 "Verified delivery information is required before "
#                 "submitting a refund request."
#             )

#         latest_delivery = max(
#             shipment.delivered_at
#             for shipment in delivered_shipments
#         )

#         # Normalize timezone before comparing dates.
#         if latest_delivery.tzinfo is None:
#             latest_delivery = latest_delivery.replace(tzinfo=timezone.utc)

#         elapsed_days = (
#             datetime.now(timezone.utc).date()
#             - latest_delivery.date()
#         ).days

#         if elapsed_days < 0:
#             raise ValueError("Delivery date requires verification.")

#         if elapsed_days > RETURN_WINDOW_DAYS:
#             raise ValueError(
#                 "The seven-calendar-day refund request window has expired."
#             )

#         # Check whether the reason is within the preliminary policy scope.
#         normalized_reason = reason.lower()

#         is_change_of_mind = any(
#             term in normalized_reason
#             for term in CHANGE_OF_MIND_TERMS
#         )

#         if is_change_of_mind:
#             raise ValueError(
#                 "Change-of-mind requests require additional eligibility "
#                 "verification before submission."
#             )

#         has_eligible_reason = any(
#             term in normalized_reason
#             for term in ELIGIBLE_REASONS
#         )

#         if not has_eligible_reason:
#             raise ValueError(
#                 "Please describe whether the product was damaged, "
#                 "defective, incorrect, or missing components."
#             )

#         # Do not allow another pending request for this order.
#         existing_refunds = list(
#             db.scalars(
#                 select(Refund)
#                 .where(Refund.order_id == order.id)
#                 .with_for_update()
#             ).all()
#         )

#         if any(refund.status == "requested" for refund in existing_refunds):
#             raise ValueError(
#                 "A refund request is already awaiting review for this order."
#             )

#         # Calculate remaining refundable amount.
#         already_refunded = sum(
#             (
#                 refund.amount
#                 for refund in existing_refunds
#                 if refund.status in (
#                     "approved",
#                     "processing",
#                     "completed",
#                 )
#             ),
#             Decimal("0.00"),
#         )

#         remaining_amount = order.total_amount - already_refunded

#         if remaining_amount <= Decimal("0.00"):
#             raise ValueError(
#                 "No refundable balance remains for this order."
#             )

#         refund = Refund(
#             order_id=order.id,
#             amount=remaining_amount,
#             reason=reason,
#             status="requested",
#         )

#         db.add(refund)
#         db.flush()

#         assign_refund_to_agent(db, refund)

#         db.commit()
#         db.refresh(refund)

#         return refund

#     except Exception:
#         db.rollback()
#         raise


# def review_refund(
#     db: Session,
#     refund_id: UUID,
#     reviewer: User,
#     decision: str,
#     decision_notes: str,
# ) -> Refund:
#     """Record a human refund decision."""

#     if reviewer.role not in ("support_agent", "admin") or not reviewer.is_active:
#         raise PermissionError(
#             "Only active support agents or admins can review refunds."
#         )

#     if decision not in ("approved", "rejected"):
#         raise ValueError("Decision must be approved or rejected.")

#     decision_notes = decision_notes.strip()

#     if len(decision_notes) < 5:
#         raise ValueError("Decision notes must contain at least 5 characters.")

#     if len(decision_notes) > 2000:
#         raise ValueError("Decision notes cannot exceed 2000 characters.")

#     try:
#         statement = (
#             select(Refund)
#             .where(Refund.id == refund_id)
#             .with_for_update()
#         )

#         refund = db.scalar(statement)

#         if refund is None:
#             raise LookupError("Refund not found.")

#         if reviewer.role == "support_agent":
#             if refund.assigned_agent_id != reviewer.id:
#                 raise PermissionError(
#                     "You can review only refunds assigned to you."
#                 )

#         if refund.status != "requested":
#             raise ValueError(
#                 "This refund has already been reviewed or processed."
#             )

#         refund.status = decision
#         refund.reviewed_by = reviewer.id
#         refund.reviewed_at = datetime.now(timezone.utc)
#         refund.decision_notes = decision_notes

#         db.commit()
#         db.refresh(refund)

#         return refund

#     except Exception:
#         db.rollback()
#         raise















from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.refund import Refund
from app.models.ticket import Ticket
from app.models.user import User


RETURN_WINDOW_DAYS = 7

ACTIVE_TICKET_STATUSES = (
    "open",
    "in_progress",
    "waiting_on_customer",
)

ELIGIBLE_REASONS = (
    "damaged",
    "defective",
    "incorrect item",
    "wrong item",
    "missing component",
    "missing accessory",
    "different from description",
)

CHANGE_OF_MIND_TERMS = (
    "change of mind",
    "changed my mind",
    "don't want",
    "do not want",
    "no longer need",
)


def get_least_loaded_refund_agent(db: Session) -> User | None:
    """Select an active agent using tickets and pending refunds."""

    ticket_counts = (
        select(
            Ticket.assigned_agent_id.label("agent_id"),
            func.count(Ticket.id).label("ticket_count"),
        )
        .where(
            Ticket.status.in_(ACTIVE_TICKET_STATUSES),
            Ticket.assigned_agent_id.is_not(None),
        )
        .group_by(Ticket.assigned_agent_id)
        .subquery()
    )

    refund_counts = (
        select(
            Refund.assigned_agent_id.label("agent_id"),
            func.count(Refund.id).label("refund_count"),
        )
        .where(
            Refund.status == "requested",
            Refund.assigned_agent_id.is_not(None),
        )
        .group_by(Refund.assigned_agent_id)
        .subquery()
    )

    workload = (
        func.coalesce(ticket_counts.c.ticket_count, 0)
        + func.coalesce(refund_counts.c.refund_count, 0)
    )

    statement = (
        select(User)
        .outerjoin(
            ticket_counts,
            ticket_counts.c.agent_id == User.id,
        )
        .outerjoin(
            refund_counts,
            refund_counts.c.agent_id == User.id,
        )
        .where(
            User.role == "support_agent",
            User.is_active.is_(True),
        )
        .order_by(workload.asc(), User.created_at.asc())
        .limit(1)
    )

    return db.scalar(statement)


def assign_refund_to_agent(db: Session, refund: Refund) -> Refund:
    """Assign a refund to the least-loaded active support agent."""

    agent = get_least_loaded_refund_agent(db)
    refund.assigned_agent_id = agent.id if agent else None

    db.flush()
    return refund


def create_refund_request(
    db: Session,
    customer: User,
    order_number: str,
    order_item_id: UUID,
    quantity: int,
    reason: str,
) -> Refund:
    """
    Create an item-level customer refund request.

    Refund amount = item unit price * requested quantity.
    The request remains pending human review.
    No payment transaction is executed.
    """

    if customer.role != "customer" or not customer.is_active:
        raise PermissionError("Only active customers can request refunds.")

    order_number = order_number.strip()
    reason = reason.strip()

    if not order_number:
        raise ValueError("Order number is required.")

    if quantity <= 0:
        raise ValueError("Refund quantity must be greater than zero.")

    if len(reason) < 10 or len(reason) > 2000:
        raise ValueError("Refund reason must contain 10 to 2000 characters.")

    try:
        # Lock the customer's order.
        order_statement = (
            select(Order)
            .where(
                Order.order_number == order_number,
                Order.user_id == customer.id,
            )
            .with_for_update()
        )

        order = db.scalar(order_statement)

        if order is None:
            raise LookupError(
                "Order was not found or does not belong to this customer."
            )

        if order.payment_status not in ("paid", "partially_refunded"):
            raise ValueError(
                "Only paid orders can be submitted for refund review."
            )

        # Verify that the selected item belongs to this order.
        item_statement = (
            select(OrderItem)
            .where(
                OrderItem.id == order_item_id,
                OrderItem.order_id == order.id,
            )
            .with_for_update()
        )

        order_item = db.scalar(item_statement)

        if order_item is None:
            raise LookupError(
                "The selected item was not found in this order."
            )

        # Verify delivery.
        delivered_shipments = [
            shipment
            for shipment in order.shipments
            if shipment.status == "delivered"
            and shipment.delivered_at is not None
        ]

        if not delivered_shipments:
            raise ValueError(
                "Verified delivery information is required before "
                "submitting a refund request."
            )

        # Normalize timestamps before comparing them.
        delivery_dates = [
            (
                shipment.delivered_at.replace(tzinfo=timezone.utc)
                if shipment.delivered_at.tzinfo is None
                else shipment.delivered_at.astimezone(timezone.utc)
            )
            for shipment in delivered_shipments
        ]

        latest_delivery = max(delivery_dates)

        elapsed_days = (
            datetime.now(timezone.utc).date()
            - latest_delivery.date()
        ).days

        if elapsed_days < 0:
            raise ValueError("Delivery date requires verification.")

        if elapsed_days > RETURN_WINDOW_DAYS:
            raise ValueError(
                "The seven-calendar-day refund request window has expired."
            )

        # Validate the reason.
        normalized_reason = reason.lower()

        is_change_of_mind = any(
            term in normalized_reason
            for term in CHANGE_OF_MIND_TERMS
        )

        if is_change_of_mind:
            raise ValueError(
                "Change-of-mind requests require additional eligibility "
                "verification before submission."
            )

        has_eligible_reason = any(
            term in normalized_reason
            for term in ELIGIBLE_REASONS
        )

        if not has_eligible_reason:
            raise ValueError(
                "Please describe whether the product was damaged, "
                "defective, incorrect, or missing components."
            )

        # Load refund history for this specific order item.
        existing_refunds = list(
            db.scalars(
                select(Refund)
                .where(
                    Refund.order_item_id == order_item.id,
                )
                .with_for_update()
            ).all()
        )

        # Permit only one pending request per item.
        if any(
            refund.status == "requested"
            for refund in existing_refunds
        ):
            raise ValueError(
                "A refund request for this item is already awaiting review."
            )

        # Count quantities already approved or processed.
        already_refunded_quantity = sum(
            refund.quantity or 0
            for refund in existing_refunds
            if refund.status in (
                "approved",
                "processing",
                "completed",
            )
        )

        remaining_quantity = (
            order_item.quantity - already_refunded_quantity
        )

        if remaining_quantity <= 0:
            raise ValueError(
                "No refundable quantity remains for this item."
            )

        if quantity > remaining_quantity:
            raise ValueError(
                f"Only {remaining_quantity} unit(s) remain eligible "
                "for a refund for this item."
            )

        # Calculate the refund using the selected item's unit price.
        refund_amount = (
            Decimal(str(order_item.unit_price))
            * quantity
        ).quantize(Decimal("0.01"))

        if refund_amount <= Decimal("0.00"):
            raise ValueError("The calculated refund amount must be positive.")

        refund = Refund(
            order_id=order.id,
            order_item_id=order_item.id,
            quantity=quantity,
            amount=refund_amount,
            reason=reason,
            status="requested",
        )

        db.add(refund)
        db.flush()

        assign_refund_to_agent(db, refund)

        db.commit()
        db.refresh(refund)

        return refund

    except Exception:
        db.rollback()
        raise


def review_refund(
    db: Session,
    refund_id: UUID,
    reviewer: User,
    decision: str,
    decision_notes: str,
) -> Refund:
    """Record a human refund decision."""

    if reviewer.role not in ("support_agent", "admin") or not reviewer.is_active:
        raise PermissionError(
            "Only active support agents or admins can review refunds."
        )

    if decision not in ("approved", "rejected"):
        raise ValueError("Decision must be approved or rejected.")

    decision_notes = decision_notes.strip()

    if len(decision_notes) < 5:
        raise ValueError("Decision notes must contain at least 5 characters.")

    if len(decision_notes) > 2000:
        raise ValueError("Decision notes cannot exceed 2000 characters.")

    try:
        statement = (
            select(Refund)
            .where(Refund.id == refund_id)
            .with_for_update()
        )

        refund = db.scalar(statement)

        if refund is None:
            raise LookupError("Refund not found.")

        if reviewer.role == "support_agent":
            if refund.assigned_agent_id != reviewer.id:
                raise PermissionError(
                    "You can review only refunds assigned to you."
                )

        if refund.status != "requested":
            raise ValueError(
                "This refund has already been reviewed or processed."
            )

        refund.status = decision
        refund.reviewed_by = reviewer.id
        refund.reviewed_at = datetime.now(timezone.utc)
        refund.decision_notes = decision_notes

        db.commit()
        db.refresh(refund)

        return refund

    except Exception:
        db.rollback()
        raise
