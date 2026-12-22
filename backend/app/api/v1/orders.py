
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.services.order_service import get_order_details


router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)


@router.get("/{order_number}")
def get_my_order(
    order_number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        order = get_order_details(
            db=db,
            current_user=current_user,
            order_number=order_number,
        )

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found.",
            )

        return order

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )
