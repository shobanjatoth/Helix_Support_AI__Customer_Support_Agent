
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.models.customer_profile import CustomerProfile
from app.schemas.customer import (
    CustomerProfileResponse,
    CustomerProfileUpdate,
)


router = APIRouter(
    prefix="/customers",
    tags=["Customers"],
)


@router.get(
    "/profile",
    response_model=CustomerProfileResponse,
)
def get_profile(
    current_user: User = Depends(get_current_user),
):
    if not current_user.profile:
        raise HTTPException(
            status_code=404,
            detail="Customer profile not found",
        )

    return current_user.profile


@router.put(
    "/profile",
    response_model=CustomerProfileResponse,
)
def update_profile(
    data: CustomerProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = db.query(CustomerProfile).filter(
        CustomerProfile.user_id == current_user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Customer profile not found",
        )

    updates = data.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)

    return profile
