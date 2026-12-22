
# from fastapi import APIRouter, Depends
# from sqlalchemy.orm import Session

# from app.core.database import get_db
# from app.dependencies.auth import require_role
# from app.models.user import User


# router = APIRouter(
#     prefix="/admin",
#     tags=["Admin"],
# )


# @router.get("/agents")
# def get_support_agents(
#     db: Session = Depends(get_db),
#     current_user: User = Depends(require_role("admin")),
# ):
#     agents = (
#         db.query(User)
#         .filter(
#             User.role == "support_agent",
#             User.is_active.is_(True),
#         )
#         .order_by(User.created_at.asc())
#         .all()
#     )

#     return [
#         {
#             "id": str(agent.id),
#             "email": agent.email,
#             "role": agent.role,
#             "is_active": agent.is_active,
#             "created_at": agent.created_at,
#         }
#         for agent in agents
#     ]











from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import require_role
from app.models.ticket import Ticket
from app.models.user import User


router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
)


# --------------------------------------------------
# 1. List active support agents
# --------------------------------------------------

@router.get("/agents")
def get_support_agents(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    agents = (
        db.query(User)
        .filter(
            User.role == "support_agent",
            User.is_active.is_(True),
        )
        .order_by(User.created_at.asc())
        .all()
    )

    return [
        {
            "id": str(agent.id),
            "email": agent.email,
            "role": agent.role,
            "is_active": agent.is_active,
            "created_at": agent.created_at,
        }
        for agent in agents
    ]


# --------------------------------------------------
# 2. Customer analytics
# --------------------------------------------------

@router.get("/analytics/customers")
def get_customer_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    total_customers = db.scalar(
        select(func.count(User.id)).where(
            User.role == "customer"
        )
    ) or 0

    active_customers = db.scalar(
        select(func.count(User.id)).where(
            User.role == "customer",
            User.is_active.is_(True),
        )
    ) or 0

    inactive_customers = total_customers - active_customers

    return {
        "total_customers": total_customers,
        "active_customers": active_customers,
        "inactive_customers": inactive_customers,
    }


# --------------------------------------------------
# 3. Support agent performance
# --------------------------------------------------

@router.get("/analytics/agents")
def get_agent_performance(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    statement = (
        select(
            User.id,
            User.email,
            User.is_active,
            func.count(Ticket.id).label("total_tickets"),
            func.sum(
                case(
                    (Ticket.status.in_(["resolved", "closed"]), 1),
                    else_=0,
                )
            ).label("resolved_tickets"),
            func.sum(
                case(
                    (
                        Ticket.status.in_(
                            ["open", "in_progress", "waiting_on_customer"]
                        ),
                        1,
                    ),
                    else_=0,
                )
            ).label("pending_tickets"),
        )
        .outerjoin(
            Ticket,
            Ticket.assigned_agent_id == User.id,
        )
        .where(User.role == "support_agent")
        .group_by(User.id, User.email, User.is_active)
        .order_by(User.email.asc())
    )

    results = db.execute(statement).all()

    return [
        {
            "id": str(row.id),
            "email": row.email,
            "is_active": row.is_active,
            "total_tickets": row.total_tickets,
            "resolved_tickets": row.resolved_tickets or 0,
            "pending_tickets": row.pending_tickets or 0,
        }
        for row in results
    ]


# --------------------------------------------------
# 4. Ticket creation trends
# --------------------------------------------------

@router.get("/analytics/ticket-trends")
def get_ticket_trends(
    days: int = Query(default=7, ge=7, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    today = datetime.now(timezone.utc).date()
    start_date = today - timedelta(days=days - 1)

    start_datetime = datetime.combine(
        start_date,
        datetime.min.time(),
        tzinfo=timezone.utc,
    )

    statement = (
        select(
            func.date(Ticket.created_at).label("ticket_date"),
            func.count(Ticket.id).label("ticket_count"),
        )
        .where(Ticket.created_at >= start_datetime)
        .group_by(func.date(Ticket.created_at))
        .order_by(func.date(Ticket.created_at))
    )

    results = db.execute(statement).all()

    daily_counts = {
        row.ticket_date: row.ticket_count
        for row in results
    }

    trend_data = []

    for offset in range(days):
        current_date = start_date + timedelta(days=offset)

        trend_data.append(
            {
                "date": current_date.isoformat(),
                "tickets": daily_counts.get(current_date, 0),
            }
        )

    return {
        "days": days,
        "total_tickets": sum(item["tickets"] for item in trend_data),
        "data": trend_data,
    }
