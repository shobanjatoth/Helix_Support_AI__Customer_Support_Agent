
# from fastapi import APIRouter, Depends, HTTPException, status
# from sqlalchemy import select
# from sqlalchemy.orm import Session

# from app.core.database import get_db
# from app.dependencies.auth import get_current_user, require_role
# from app.models.ticket import Ticket
# from app.models.user import User
# from app.schemas.ticket import TicketCreate, TicketResponse
# from app.services.ticket_service import create_support_ticket


# router = APIRouter(
#     prefix="/tickets",
#     tags=["Support Tickets"],
# )


# @router.post(
#     "",
#     response_model=TicketResponse,
#     status_code=status.HTTP_201_CREATED,
# )
# def create_ticket(
#     data: TicketCreate,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(require_role("customer")),
# ):
#     try:
#         ticket = create_support_ticket(
#             db=db,
#             customer=current_user,
#             subject=data.subject,
#             description=data.description,
#             category=data.category,
#             priority=data.priority,
#             order_id=data.order_id,
#             chat_session_id=data.chat_session_id,
#             source="manual",
#         )

#         return ticket

#     except ValueError as exc:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail=str(exc),
#         )


# @router.get(
#     "/my",
#     response_model=list[TicketResponse],
# )
# def get_my_tickets(
#     db: Session = Depends(get_db),
#     current_user: User = Depends(require_role("customer")),
# ):
#     statement = (
#         select(Ticket)
#         .where(Ticket.customer_id == current_user.id)
#         .order_by(Ticket.created_at.desc())
#     )

#     return list(db.scalars(statement).all())


# @router.get(
#     "/assigned",
#     response_model=list[TicketResponse],
# )
# def get_assigned_tickets(
#     db: Session = Depends(get_db),
#     current_user: User = Depends(
#         require_role("support_agent", "admin")
#     ),
# ):
#     statement = select(Ticket).order_by(Ticket.created_at.desc())

#     if current_user.role == "support_agent":
#         statement = statement.where(
#             Ticket.assigned_agent_id == current_user.id
#         )

#     return list(db.scalars(statement).all())








from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import require_role
from app.models.ticket import Ticket
from app.models.user import User


from app.schemas.ticket_message import (
    TicketMessageCreate,
    TicketMessageResponse,
)

from app.services.ticket_message_service import (
    get_ticket_messages,
    create_ticket_message,
)



from app.schemas.ticket import (
    TicketCreate,
    TicketResponse,
    TicketUpdate,
)
from app.services.ticket_service import create_support_ticket


router = APIRouter(
    prefix="/tickets",
    tags=["Support Tickets"],
)


@router.post(
    "",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket(
    data: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("customer")),
):
    try:
        ticket = create_support_ticket(
            db=db,
            customer=current_user,
            subject=data.subject,
            description=data.description,
            category=data.category,
            priority=data.priority,
            order_id=data.order_id,
            chat_session_id=data.chat_session_id,
            source="manual",
        )
        return ticket

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.get(
    "/my",
    response_model=list[TicketResponse],
)
def get_my_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("customer")),
):
    statement = (
        select(Ticket)
        .where(Ticket.customer_id == current_user.id)
        .order_by(Ticket.created_at.desc())
    )

    return list(db.scalars(statement).all())


@router.get(
    "/assigned",
    response_model=list[TicketResponse],
)
def get_assigned_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("support_agent", "admin")
    ),
):
    statement = select(Ticket).order_by(Ticket.created_at.desc())

    if current_user.role == "support_agent":
        statement = statement.where(
            Ticket.assigned_agent_id == current_user.id
        )

    return list(db.scalars(statement).all())


@router.get(
    "/{ticket_id}/messages",
    response_model=list[TicketMessageResponse],
)
def get_ticket_conversation(
    ticket_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("customer", "support_agent", "admin")
    ),
):
    ticket = db.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found.",
        )

    try:
        return get_ticket_messages(
            db=db,
            ticket_id=ticket_id,
            current_user=current_user,
        )

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )
        
        
        
@router.post(
    "/{ticket_id}/messages",
    response_model=TicketMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def send_ticket_message(
    ticket_id: UUID,
    data: TicketMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("customer", "support_agent", "admin")
    ),
):
    ticket = db.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found.",
        )

    try:
        return create_ticket_message(
            db=db,
            ticket_id=ticket_id,
            sender=current_user,
            message=data.message,
        )

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )














@router.get(
    "/{ticket_id}",
    response_model=TicketResponse,
)
def get_ticket(
    ticket_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("customer", "support_agent", "admin")
    ),
):
    ticket = db.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found.",
        )

    if current_user.role == "customer":
        if ticket.customer_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot access this ticket.",
            )

    elif current_user.role == "support_agent":
        if ticket.assigned_agent_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This ticket is not assigned to you.",
            )

    return ticket


@router.patch(
    "/{ticket_id}",
    response_model=TicketResponse,
)
def update_ticket(
    ticket_id: UUID,
    data: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("support_agent", "admin")
    ),
):
    ticket = db.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found.",
        )

    # Support agents can update only their assigned tickets.
    if (
        current_user.role == "support_agent"
        and ticket.assigned_agent_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update tickets assigned to you.",
        )

    updates = data.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one field to update.",
        )

    # Only admins can change agent assignment.
    if (
        "assigned_agent_id" in updates
        and current_user.role != "admin"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can reassign tickets.",
        )

    # Validate the new assigned agent.
    if "assigned_agent_id" in updates:
        agent_id = updates["assigned_agent_id"]

        if agent_id is not None:
            agent = db.scalar(
                select(User).where(
                    User.id == agent_id,
                    User.role == "support_agent",
                    User.is_active.is_(True),
                )
            )

            if agent is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid or inactive support agent.",
                )

    # Update ticket fields.
    for field, value in updates.items():
        setattr(ticket, field, value)

    # Maintain closed_at based on ticket status.
    if "status" in updates:
        if updates["status"] in ("resolved", "closed"):
            if ticket.closed_at is None:
                ticket.closed_at = datetime.now(timezone.utc)
        else:
            ticket.closed_at = None

    try:
        db.commit()
        db.refresh(ticket)
        return ticket

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update ticket.",
        )
