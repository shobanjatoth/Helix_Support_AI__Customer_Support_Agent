
from uuid import UUID

from sqlalchemy import select

from app.agents.state import SupportAgentState
from app.core.database import SessionLocal
from app.models.user import User
from app.services.order_service import get_order_details


def order_node(state: SupportAgentState) -> dict:
    """
    Retrieve an order using the authenticated customer's ID.

    The order service verifies ownership before returning details.
    """

    user_id = state.get("user_id", "").strip()
    order_number = state.get("order_number", "").strip()

    if not user_id:
        return {
            "order_details": {},
            "order_found": False,
            "order_lookup_status": "missing_user_id",
            "error": "Authenticated customer information is missing.",
        }

    if not order_number:
        return {
            "order_details": {},
            "order_found": False,
            "order_lookup_status": "missing_order_number",
            "error": "",
        }

    try:
        customer_uuid = UUID(user_id)

        db = SessionLocal()

        try:
            customer = db.scalar(
                select(User).where(User.id == customer_uuid)
            )

            if not customer:
                return {
                    "order_details": {},
                    "order_found": False,
                    "order_lookup_status": "customer_not_found",
                    "error": "Authenticated customer was not found.",
                }

            result = get_order_details(
                db=db,
                current_user=customer,
                order_number=order_number,
            )

            if result is None:
                return {
                    "order_details": {},
                    "order_found": False,
                    "order_lookup_status": "order_not_found",
                    "error": "",
                }

            return {
                "order_details": result,
                "order_found": True,
                "order_lookup_status": "found",
                "error": "",
            }

        finally:
            db.close()

    except ValueError:
        return {
            "order_details": {},
            "order_found": False,
            "order_lookup_status": "invalid_user_id",
            "error": "Invalid authenticated customer ID.",
        }

    except Exception as exc:
        return {
            "order_details": {},
            "order_found": False,
            "order_lookup_status": "lookup_failed",
            "error": f"Order lookup failed: {str(exc)}",
        }
