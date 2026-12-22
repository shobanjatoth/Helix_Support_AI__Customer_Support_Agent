
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.agents.state import SupportAgentState
from app.core.database import SessionLocal
from app.models.order import Order
from app.models.refund import Refund
from app.models.order_item import OrderItem
from app.models.shipment import Shipment


RETURN_WINDOW_DAYS = 7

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


def refund_agent(state: SupportAgentState) -> dict:
    """
    Refund Agent.

    Assesses preliminary refund eligibility using verified
    order, payment, shipment, and existing refund information.

    This agent never creates or approves a refund.
    Human approval is required for every refund decision.
    """

    user_id = state.get("user_id", "").strip()
    order_number = state.get("order_number", "").strip()
    query = state.get("query", "").strip().lower()

    def result(
        eligibility: str,
        reason: str,
        details: dict | None = None,
    ) -> dict:
        refund_result = {
            "agent": "refund_agent",
            "status": "completed",
            "eligibility": eligibility,
            "reason": reason,
            "details": details or {},
            "human_approval_required": True,
            "refund_created": False,
        }

        return {
            "refund_eligibility": eligibility,
            "refund_reason": reason,
            "refund_result": refund_result,
            "active_agent": "refund_agent",
            "agent_results": {
                **state.get("agent_results", {}),
                "refund_agent": refund_result,
            },
            "agent_status": {
                **state.get("agent_status", {}),
                "refund_agent": "completed",
            },
            "agent_handoff_count": (
                state.get("agent_handoff_count", 0) + 1
            ),
        }

    if not user_id:
        return result(
            "needs_information",
            "Authenticated customer information is missing.",
        )

    if not order_number:
        return result(
            "needs_information",
            "Please provide your order number.",
        )

    if not query:
        return result(
            "needs_information",
            "Please explain why you are requesting a refund.",
        )

    try:
        customer_uuid = UUID(user_id)

    except ValueError:
        return result(
            "needs_information",
            "The authenticated customer ID is invalid.",
        )

    db = SessionLocal()

    try:
        statement = (
            select(Order)
            .options(
                selectinload(Order.items).selectinload(
                    OrderItem.product
                ),
                selectinload(Order.shipments),
                selectinload(Order.refunds),
            )
            .where(
                Order.order_number == order_number,
                Order.user_id == customer_uuid,
            )
        )

        order = db.scalar(statement)

        if order is None:
            return result(
                "needs_information",
                "Order was not found or does not belong to this customer.",
            )

        details = {
            "order_number": order.order_number,
            "order_status": order.status,
            "payment_status": order.payment_status,
            "total_amount": str(order.total_amount),
        }

        # Check existing refund records before assessing eligibility.
        existing_refunds = list(order.refunds)

        if existing_refunds:
            details["existing_refunds"] = [
                {
                    "status": refund.status,
                    "amount": str(refund.amount),
                    "reason": refund.reason,
                }
                for refund in existing_refunds
            ]

            return result(
                "human_review",
                "Existing refund records were found for this order. "
                "A support agent must check for duplicate requests.",
                details,
            )

        if order.payment_status not in (
            "paid",
            "partially_refunded",
        ):
            return result(
                "human_review",
                "The payment status requires verification before "
                "a refund request can proceed.",
                details,
            )

        delivered_shipments = [
            shipment
            for shipment in order.shipments
            if shipment.status == "delivered"
            and shipment.delivered_at is not None
        ]

        if not delivered_shipments:
            return result(
                "needs_information",
                "Verified delivery information is unavailable.",
                details,
            )

        delivered_dates = [
            shipment.delivered_at.date()
            for shipment in delivered_shipments
        ]

        latest_delivery_date = max(delivered_dates)
        current_date = datetime.now(timezone.utc).date()

        elapsed_days = (current_date - latest_delivery_date).days

        details["delivery_date"] = latest_delivery_date.isoformat()
        details["elapsed_days_since_delivery"] = elapsed_days
        details["return_window_days"] = RETURN_WINDOW_DAYS

        if elapsed_days < 0:
            return result(
                "human_review",
                "The recorded delivery date is in the future. "
                "Delivery information must be verified.",
                details,
            )

        if elapsed_days > RETURN_WINDOW_DAYS:
            return result(
                "not_eligible",
                "The request is outside the seven-calendar-day "
                "return window.",
                details,
            )

        # Check whether the requested reason matches policy categories.
        eligible_reason = any(
            term in query for term in ELIGIBLE_REASONS
        )

        change_of_mind = any(
            term in query for term in CHANGE_OF_MIND_TERMS
        )

        if change_of_mind:
            return result(
                "human_review",
                "Change-of-mind returns require confirmation that "
                "the product is unused and in its original packaging.",
                details,
            )

        if not eligible_reason:
            return result(
                "human_review",
                "The return reason needs further assessment "
                "against the policy.",
                details,
            )

        details["eligible_reason_detected"] = True

        return result(
            "potentially_eligible",
            "The order meets the preliminary delivery-window "
            "and payment checks. Product condition, exclusions, "
            "and supporting evidence still require human review.",
            details,
        )

    except Exception:
        return result(
            "human_review",
            "Refund eligibility could not be assessed due to "
            "a system error. Support review is required.",
        )

    finally:
        db.close()
