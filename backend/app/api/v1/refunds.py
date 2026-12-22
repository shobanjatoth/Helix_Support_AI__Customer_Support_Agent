


from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.dependencies.auth import require_role
from app.models.order import Order
from app.models.refund import Refund
from app.models.user import User
from app.schemas.refund import (
    RefundRequestCreate,
    RefundResponse,
    RefundReviewDecision,
)
from app.services.refund_service import (
    create_refund_request,
    review_refund,
)


router = APIRouter(
    prefix="/refunds",
    tags=["Refunds"],
)


@router.post(
    "",
    response_model=RefundResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_refund_request(
    data: RefundRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("customer")),
):
    try:
        return create_refund_request(
            db=db,
            customer=current_user,
            order_number=data.order_number,
            order_item_id=data.order_item_id,
            quantity=data.quantity,
            reason=data.reason,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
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
    "/my",
    response_model=list[RefundResponse],
)
def get_my_refunds(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("customer")),
):
    statement = (
        select(Refund)
        .join(Order, Refund.order_id == Order.id)
        .where(Order.user_id == current_user.id)
        .order_by(Refund.created_at.desc())
    )

    return list(db.scalars(statement).all())


@router.get(
    "/pending",
    response_model=list[RefundResponse],
)
def get_pending_refunds(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("support_agent", "admin")
    ),
):
    statement = (
        select(Refund)
        .where(Refund.status == "requested")
        .order_by(Refund.created_at.asc())
    )

    if current_user.role == "support_agent":
        statement = statement.where(
            Refund.assigned_agent_id == current_user.id
        )

    return list(db.scalars(statement).all())


@router.get(
    "/{refund_id}",
    response_model=RefundResponse,
)
def get_refund(
    refund_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("customer", "support_agent", "admin")
    ),
):
    statement = (
        select(Refund)
        .options(selectinload(Refund.order))
        .where(Refund.id == refund_id)
    )

    refund = db.scalar(statement)

    if refund is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Refund not found.",
        )

    if current_user.role == "customer":
        if refund.order.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot access this refund.",
            )

    elif current_user.role == "support_agent":
        if refund.assigned_agent_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This refund is not assigned to you.",
            )

    return refund


@router.patch(
    "/{refund_id}/review",
    response_model=RefundResponse,
)
def review_refund_request(
    refund_id: UUID,
    data: RefundReviewDecision,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("support_agent", "admin")
    ),
):
    try:
        return review_refund(
            db=db,
            refund_id=refund_id,
            reviewer=current_user,
            decision=data.status,
            decision_notes=data.decision_notes,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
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
