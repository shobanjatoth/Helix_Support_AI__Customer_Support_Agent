
# import uuid

# from fastapi import APIRouter, Depends, HTTPException, Query, status
# from sqlalchemy.orm import Session

# from app.core.database import get_db
# from app.dependencies.auth import get_current_user, require_role
# from app.models.user import User
# from app.schemas.product import (
#     ProductCreate,
#     ProductUpdate,
#     ProductResponse,
# )
# from app.services import product_service


# router = APIRouter(
#     prefix="/products",
#     tags=["Products"],
# )


# @router.post(
#     "",
#     response_model=ProductResponse,
#     status_code=status.HTTP_201_CREATED,
# )
# def create_product(
#     data: ProductCreate,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(require_role("admin")),
# ):
#     try:
#         return product_service.create_product(db, data)
#     except ValueError as exc:
#         raise HTTPException(
#             status_code=status.HTTP_409_CONFLICT,
#             detail=str(exc),
#         )


# @router.get(
#     "",
#     response_model=list[ProductResponse],
# )
# def list_products(
#     skip: int = Query(default=0, ge=0),
#     limit: int = Query(default=20, ge=1, le=100),
#     search: str | None = None,
#     category: str | None = None,
#     include_inactive: bool = False,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user),
# ):
#     staff_user = current_user.role in {"admin", "support_agent"}

#     if include_inactive and not staff_user:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail="Insufficient permissions",
#         )

#     return product_service.get_products(
#         db=db,
#         skip=skip,
#         limit=limit,
#         search=search,
#         category=category,
#         include_inactive=include_inactive,
#     )


# @router.get(
#     "/{product_id}",
#     response_model=ProductResponse,
# )
# def get_product(
#     product_id: uuid.UUID,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_user),
# ):
#     product = product_service.get_product(db, product_id)

#     if not product:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Product not found",
#         )

#     if not product.is_active and current_user.role == "customer":
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Product not found",
#         )

#     return product


# @router.put(
#     "/{product_id}",
#     response_model=ProductResponse,
# )
# def update_product(
#     product_id: uuid.UUID,
#     data: ProductUpdate,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(require_role("admin")),
# ):
#     product = product_service.get_product(db, product_id)

#     if not product:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Product not found",
#         )

#     try:
#         return product_service.update_product(db, product, data)
#     except ValueError as exc:
#         raise HTTPException(
#             status_code=status.HTTP_409_CONFLICT,
#             detail=str(exc),
#         )


# @router.patch(
#     "/{product_id}/deactivate",
#     response_model=ProductResponse,
# )
# def deactivate_product(
#     product_id: uuid.UUID,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(require_role("admin")),
# ):
#     product = product_service.get_product(db, product_id)

#     if not product:
#         raise HTTPException(
#             status_code=status.HTTP_404_NOT_FOUND,
#             detail="Product not found",
#         )

#     return product_service.deactivate_product(db, product)













import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_role
from app.models.user import User
from app.schemas.product import (
    ProductCreate,
    ProductResponse,
    ProductUpdate,
)
from app.services.product_service import (
    create_product,
    deactivate_product,
    get_product,
    list_products,
    update_product,
)


router = APIRouter(
    prefix="/products",
    tags=["Products"],
)


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product_endpoint(
    data: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    return create_product(db, data)


@router.get(
    "",
    response_model=list[ProductResponse],
)
def list_products_endpoint(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, max_length=255),
    category: str | None = Query(default=None, max_length=100),
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if include_inactive and current_user.role not in {
        "admin",
        "support_agent",
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view inactive products",
        )

    return list_products(
        db=db,
        skip=skip,
        limit=limit,
        search=search,
        category=category,
        include_inactive=include_inactive,
    )


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
)
def get_product_endpoint(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    product = get_product(db, product_id)

    if not product.is_active and current_user.role == "customer":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    return product


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
)
def update_product_endpoint(
    product_id: uuid.UUID,
    data: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    return update_product(db, product_id, data)


@router.patch(
    "/{product_id}/deactivate",
    response_model=ProductResponse,
)
def deactivate_product_endpoint(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    return deactivate_product(db, product_id)
