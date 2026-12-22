
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.ticket import Ticket
from app.models.user import User
from app.models.order import Order
from app.models.chat_session import ChatSession


ACTIVE_TICKET_STATUSES = (
    "open",
    "in_progress",
    "waiting_on_customer",
)


def generate_ticket_number() -> str:
    """Generate a unique, human-readable ticket number."""

    return f"HELIX-TKT-{uuid.uuid4().hex[:12].upper()}"


def get_least_loaded_agent(db: Session):
    """Find the active support agent with the fewest active tickets."""

    active_ticket_count = func.count(Ticket.id)

    statement = (
        select(User)
        .outerjoin(
            Ticket,
            (Ticket.assigned_agent_id == User.id)
            & (Ticket.status.in_(ACTIVE_TICKET_STATUSES)),
        )
        .where(
            User.role == "support_agent",
            User.is_active.is_(True),
        )
        .group_by(User.id)
        .order_by(active_ticket_count.asc(), User.created_at.asc())
        .limit(1)
    )

    return db.scalar(statement)


def create_support_ticket(
    db: Session,
    customer: User,
    subject: str,
    description: str,
    category: str = "general",
    priority: str = "normal",
    order_id: uuid.UUID | None = None,
    chat_session_id: uuid.UUID | None = None,
    source: str = "chat",
) -> Ticket:
    """Create a customer support ticket and assign an agent."""

    if customer.role != "customer":
        raise ValueError("Only customers can create support tickets.")

    if not customer.is_active:
        raise ValueError("Inactive customers cannot create tickets.")

    if priority not in ("low", "normal", "high", "urgent"):
        raise ValueError("Invalid ticket priority.")

    if source not in ("chat", "manual"):
        raise ValueError("Invalid ticket source.")

    if not subject.strip():
        raise ValueError("Ticket subject cannot be empty.")

    if not description.strip():
        raise ValueError("Ticket description cannot be empty.")

    if order_id is not None:
        order = db.scalar(
            select(Order).where(
                Order.id == order_id,
                Order.user_id == customer.id,
            )
        )

        if order is None:
            raise ValueError("Order not found or does not belong to customer.")

    if chat_session_id is not None:
        session = db.scalar(
            select(ChatSession).where(
                ChatSession.id == chat_session_id,
                ChatSession.user_id == customer.id,
            )
        )

        if session is None:
            raise ValueError("Chat session not found or does not belong to customer.")

    assigned_agent = get_least_loaded_agent(db)

    ticket = Ticket(
        ticket_number=generate_ticket_number(),
        customer_id=customer.id,
        assigned_agent_id=(
            assigned_agent.id if assigned_agent else None
        ),
        order_id=order_id,
        chat_session_id=chat_session_id,
        subject=subject.strip(),
        description=description.strip(),
        category=category,
        priority=priority,
        status="open",
        source=source,
    )

    try:
        db.add(ticket)
        db.commit()
        db.refresh(ticket)

        return ticket

    except Exception:
        db.rollback()
        raise


def get_customer_tickets(
    db: Session,
    customer: User,
) -> list[Ticket]:
    """Return tickets belonging to the authenticated customer."""

    statement = (
        select(Ticket)
        .where(Ticket.customer_id == customer.id)
        .order_by(Ticket.created_at.desc())
    )

    return list(db.scalars(statement).all())
