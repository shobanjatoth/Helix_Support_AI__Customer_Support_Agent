
# from uuid import UUID

# from sqlalchemy import select

# from app.agents.state import SupportAgentState
# from app.core.database import SessionLocal
# from app.models.user import User
# from app.services.ticket_service import create_support_ticket



# def detect_ticket_category(query: str) -> str:
#     """Identify the general category of an escalation."""

#     text = query.lower()

#     if any(word in text for word in [
#         "delivery", "shipping", "shipment", "package",
#         "tracking", "delayed", "delay", "late delivery",
#         "late order", "parcel"
#     ]):
#         return "delivery"

#     if any(word in text for word in [
#         "refund", "return", "replacement"
#     ]):
#         return "refund"

#     if any(word in text for word in [
#         "payment", "billing", "charged", "transaction"
#     ]):
#         return "payment"

#     if any(word in text for word in [
#         "product", "defective", "damaged", "warranty"
#     ]):
#         return "product"

#     return "general"


# def escalation_node(state: SupportAgentState) -> dict:
#     """
#     Create a support ticket for an authenticated customer
#     requesting human assistance.
#     """

#     user_id = state.get("user_id", "").strip()
#     session_id = state.get("session_id", "").strip()
#     query = state.get("query", "").strip()
#     order_number = state.get("order_number", "").strip()

#     # Require authentication and a valid chat session.
#     if not user_id or not session_id:
#         return {
#             "ticket_created": False,
#             "answer": (
#                 "Please sign in to your Helix Store account "
#                 "before requesting human support. Your ticket "
#                 "has not been created."
#             ),
#             "provider": "system",
#             "model": "ticket-escalation",
#             "sources": [],
#             "retrieved_chunks": 0,
#             "error": "Missing authenticated user or chat session.",
#         }

#     db = None

#     try:
#         customer_uuid = UUID(user_id)
#         session_uuid = UUID(session_id)

#         db = SessionLocal()

#         customer = db.scalar(
#             select(User).where(User.id == customer_uuid)
#         )

#         if customer is None:
#             raise ValueError("Customer account was not found.")

#         if customer.role != "customer" or not customer.is_active:
#             raise ValueError("Only active customers can request escalation.")

#         # Validate optional order ownership and retrieve its database ID.
#         order_id = None

#         if order_number:
#             from app.services.order_service import get_order_details

#             order_details = get_order_details(
#                 db=db,
#                 current_user=customer,
#                 order_number=order_number,
#             )

#             if order_details is None:
#                 return {
#                     "ticket_created": False,
#                     "answer": (
#                         f"I could not verify order {order_number} "
#                         "under your account. Please check the order "
#                         "number. No ticket has been created."
#                     ),
#                     "provider": "system",
#                     "model": "ticket-escalation",
#                     "sources": [],
#                     "retrieved_chunks": 0,
#                     "error": "Order not found or not owned by customer.",
#                 }

#             order_id = UUID(order_details["id"])

#         category = detect_ticket_category(query)

#         subject = (
#             f"Customer escalation - {category.title()}"
#         )

#         description = (
#             f"Customer requested human assistance through chat.\n\n"
#             f"Customer message: {query}\n"
#             f"Order number: {order_number or 'Not provided'}"
#         )

#         ticket = create_support_ticket(
#             db=db,
#             customer=customer,
#             subject=subject,
#             description=description,
#             category=category,
#             priority="normal",
#             order_id=order_id,
#             chat_session_id=session_uuid,
#             source="chat",
#         )

#         agent_message = (
#             "A support agent has been assigned to your ticket."
#             if ticket.assigned_agent_id
#             else "Your ticket has been created and is waiting for an available support agent."
#         )

#         return {
#             "ticket_created": True,
#             "ticket_id": str(ticket.id),
#             "ticket_number": ticket.ticket_number,
#             "ticket_status": ticket.status,
#             "ticket_priority": ticket.priority,
#             "assigned_agent_id": (
#                 str(ticket.assigned_agent_id)
#                 if ticket.assigned_agent_id
#                 else None
#             ),
#             "answer": (
#                 "I've created a support ticket for your request.\n\n"
#                 f"Ticket number: {ticket.ticket_number}\n"
#                 f"Status: {ticket.status}\n"
#                 f"{agent_message}\n\n"
#                 "Our support team can review your request."
#             ),
#             "provider": "system",
#             "model": "ticket-escalation",
#             "sources": [],
#             "retrieved_chunks": 0,
#             "error": "",
#         }

#     except ValueError as exc:
#         return {
#             "ticket_created": False,
#             "answer": (
#                 "I couldn't create your support ticket. "
#                 "Please check your account and chat session, "
#                 "then try again."
#             ),
#             "provider": "system",
#             "model": "ticket-escalation",
#             "sources": [],
#             "retrieved_chunks": 0,
#             "error": str(exc),
#         }

#     except Exception as exc:
#         return {
#             "ticket_created": False,
#             "answer": (
#                 "I'm unable to create your support ticket right now. "
#                 "Please try again later."
#             ),
#             "provider": "system",
#             "model": "ticket-escalation",
#             "sources": [],
#             "retrieved_chunks": 0,
#             "error": f"Ticket creation failed: {str(exc)}",
#         }

#     finally:
#         if db is not None:
#             db.close()














from uuid import UUID

from sqlalchemy import select

from app.agents.state import SupportAgentState
from app.core.database import SessionLocal
from app.models.user import User
from app.models.ticket import Ticket
from app.services.ticket_service import create_support_ticket


ACTIVE_TICKET_STATUSES = [
    "open",
    "in_progress",
    "waiting_on_customer",
]


def detect_ticket_category(query: str) -> str:
    """Identify the general category of an escalation."""

    text = query.lower()

    if any(word in text for word in [
        "delivery", "shipping", "shipment", "package",
        "tracking", "delayed", "delay", "late delivery",
        "late order", "parcel"
    ]):
        return "delivery"

    if any(word in text for word in [
        "refund", "return", "replacement"
    ]):
        return "refund"

    if any(word in text for word in [
        "payment", "billing", "charged", "transaction"
    ]):
        return "payment"

    if any(word in text for word in [
        "product", "defective", "damaged", "warranty"
    ]):
        return "product"

    return "general"


def build_ticket_response(ticket: Ticket, reused: bool = False) -> dict:
    """Build a consistent response for new or existing tickets."""

    if ticket.assigned_agent_id:
        agent_message = (
            "A support agent has been assigned to your ticket."
        )
    else:
        agent_message = (
            "Your ticket is waiting for an available support agent."
        )

    if reused:
        introduction = (
            "You already have an active support ticket for this "
            "conversation. I've retrieved your existing ticket "
            "instead of creating a duplicate."
        )
    else:
        introduction = (
            "I've created a support ticket for your request."
        )

    return {
        "ticket_created": True,
        "ticket_id": str(ticket.id),
        "ticket_number": ticket.ticket_number,
        "ticket_status": ticket.status,
        "ticket_priority": ticket.priority,
        "assigned_agent_id": (
            str(ticket.assigned_agent_id)
            if ticket.assigned_agent_id
            else None
        ),
        "answer": (
            f"{introduction}\n\n"
            f"Ticket number: {ticket.ticket_number}\n"
            f"Status: {ticket.status}\n"
            f"{agent_message}\n\n"
            "Our support team can review your request."
        ),
        "provider": "system",
        "model": "ticket-escalation",
        "sources": [],
        "retrieved_chunks": 0,
        "error": "",
    }


def escalation_node(state: SupportAgentState) -> dict:
    """
    Create a support ticket for an authenticated customer.

    Reuse an existing active ticket when the customer requests
    escalation again in the same chat session.
    """

    user_id = state.get("user_id", "").strip()
    session_id = state.get("session_id", "").strip()
    query = state.get("query", "").strip()
    order_number = state.get("order_number", "").strip()

    if not user_id or not session_id:
        return {
            "ticket_created": False,
            "answer": (
                "Please sign in to your Helix Store account "
                "before requesting human support. Your ticket "
                "has not been created."
            ),
            "provider": "system",
            "model": "ticket-escalation",
            "sources": [],
            "retrieved_chunks": 0,
            "error": "Missing authenticated user or chat session.",
        }

    db = None

    try:
        customer_uuid = UUID(user_id)
        session_uuid = UUID(session_id)

        db = SessionLocal()

        customer = db.scalar(
            select(User).where(User.id == customer_uuid)
        )

        if customer is None:
            raise ValueError("Customer account was not found.")

        if customer.role != "customer" or not customer.is_active:
            raise ValueError(
                "Only active customers can request escalation."
            )

        # Validate optional order ownership.
        order_id = None

        if order_number:
            from app.services.order_service import get_order_details

            order_details = get_order_details(
                db=db,
                current_user=customer,
                order_number=order_number,
            )

            if order_details is None:
                return {
                    "ticket_created": False,
                    "answer": (
                        f"I could not verify order {order_number} "
                        "under your account. Please check the order "
                        "number. No ticket has been created."
                    ),
                    "provider": "system",
                    "model": "ticket-escalation",
                    "sources": [],
                    "retrieved_chunks": 0,
                    "error": (
                        "Order not found or not owned by customer."
                    ),
                }

            order_id = UUID(order_details["id"])

        # Check for an existing active ticket in this chat session.
        existing_ticket = db.scalar(
            select(Ticket)
            .where(
                Ticket.customer_id == customer_uuid,
                Ticket.chat_session_id == session_uuid,
                Ticket.status.in_(ACTIVE_TICKET_STATUSES),
            )
            .order_by(Ticket.created_at.desc())
            .limit(1)
        )

        if existing_ticket is not None:
            return build_ticket_response(
                ticket=existing_ticket,
                reused=True,
            )

        # No active ticket exists. Create a new one.
        category = detect_ticket_category(query)

        subject = f"Customer escalation - {category.title()}"

        description = (
            "Customer requested human assistance through chat.\n\n"
            f"Customer message: {query}\n"
            f"Order number: {order_number or 'Not provided'}"
        )

        ticket = create_support_ticket(
            db=db,
            customer=customer,
            subject=subject,
            description=description,
            category=category,
            priority="normal",
            order_id=order_id,
            chat_session_id=session_uuid,
            source="chat",
        )

        return build_ticket_response(ticket=ticket)

    except ValueError as exc:
        return {
            "ticket_created": False,
            "answer": (
                "I couldn't create your support ticket. "
                "Please check your account and chat session, "
                "then try again."
            ),
            "provider": "system",
            "model": "ticket-escalation",
            "sources": [],
            "retrieved_chunks": 0,
            "error": str(exc),
        }

    except Exception as exc:
        return {
            "ticket_created": False,
            "answer": (
                "I'm unable to create your support ticket right now. "
                "Please try again later."
            ),
            "provider": "system",
            "model": "ticket-escalation",
            "sources": [],
            "retrieved_chunks": 0,
            "error": f"Ticket creation failed: {str(exc)}",
        }

    finally:
        if db is not None:
            db.close()
