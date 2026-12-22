
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ticket import Ticket
from app.models.ticket_message import TicketMessage
from app.models.user import User


def get_accessible_ticket(
    db: Session,
    ticket_id: UUID,
    current_user: User,
) -> Ticket:
    """Return a ticket only if the user is authorized to access it."""

    ticket = db.scalar(
        select(Ticket).where(Ticket.id == ticket_id)
    )

    if ticket is None:
        raise ValueError("Ticket not found.")

    if current_user.role == "customer":
        if ticket.customer_id != current_user.id:
            raise PermissionError("You cannot access this ticket.")

    elif current_user.role == "support_agent":
        if ticket.assigned_agent_id != current_user.id:
            raise PermissionError(
                "This ticket is not assigned to you."
            )

    elif current_user.role != "admin":
        raise PermissionError("You cannot access this ticket.")

    return ticket


def get_ticket_messages(
    db: Session,
    ticket_id: UUID,
    current_user: User,
) -> list[TicketMessage]:
    """Retrieve conversation messages for an accessible ticket."""

    get_accessible_ticket(db, ticket_id, current_user)

    statement = (
        select(TicketMessage)
        .where(TicketMessage.ticket_id == ticket_id)
        .order_by(TicketMessage.created_at.asc())
    )

    return list(db.scalars(statement).all())


def create_ticket_message(
    db: Session,
    ticket_id: UUID,
    sender: User,
    message: str,
) -> TicketMessage:
    """Create a message after validating ticket access."""

    ticket = get_accessible_ticket(
        db=db,
        ticket_id=ticket_id,
        current_user=sender,
    )

    cleaned_message = message.strip()

    if not cleaned_message:
        raise ValueError("Message cannot be empty.")

    if len(cleaned_message) > 5000:
        raise ValueError("Message cannot exceed 5000 characters.")

    if ticket.status in ("resolved", "closed"):
        raise ValueError(
            "Messages cannot be added to a resolved or closed ticket."
        )

    ticket_message = TicketMessage(
        ticket_id=ticket.id,
        sender_id=sender.id,
        message=cleaned_message,
    )

    try:
        db.add(ticket_message)
        db.commit()
        db.refresh(ticket_message)
        return ticket_message

    except Exception:
        db.rollback()
        raise
