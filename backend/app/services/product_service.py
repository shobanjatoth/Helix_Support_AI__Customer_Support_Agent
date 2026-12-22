
# from sqlalchemy import or_
# from sqlalchemy.exc import IntegrityError
# from sqlalchemy.orm import Session

# from app.models.product import Product
# from app.schemas.product import ProductCreate, ProductUpdate


# def create_product(
#     db: Session,
#     data: ProductCreate,
# ) -> Product:
#     product = Product(**data.model_dump())

#     db.add(product)

#     try:
#         db.commit()
#         db.refresh(product)
#     except IntegrityError:
#         db.rollback()
#         raise ValueError("A product with this SKU already exists.")

#     return product


# def get_product(
#     db: Session,
#     product_id,
# ) -> Product | None:
#     return db.get(Product, product_id)


# def get_products(
#     db: Session,
#     skip: int = 0,
#     limit: int = 20,
#     search: str | None = None,
#     category: str | None = None,
#     include_inactive: bool = False,
# ) -> list[Product]:

#     query = db.query(Product)

#     if not include_inactive:
#         query = query.filter(Product.is_active.is_(True))

#     if search:
#         search_term = f"%{search}%"

#         query = query.filter(
#             or_(
#                 Product.name.ilike(search_term),
#                 Product.sku.ilike(search_term),
#                 Product.brand.ilike(search_term),
#             )
#         )

#     if category:
#         query = query.filter(
#             Product.category.ilike(category)
#         )

#     return (
#         query
#         .order_by(Product.created_at.desc())
#         .offset(skip)
#         .limit(limit)
#         .all()
#     )


# def update_product(
#     db: Session,
#     product: Product,
#     data: ProductUpdate,
# ) -> Product:

#     updates = data.model_dump(exclude_unset=True)

#     required_fields = {
#         "sku",
#         "name",
#         "price",
#         "stock_quantity",
#     }

#     for field, value in updates.items():
#         if value is None and field in required_fields:
#             raise ValueError(f"{field} cannot be null.")

#         setattr(product, field, value)

#     try:
#         db.commit()
#         db.refresh(product)
#     except IntegrityError:
#         db.rollback()
#         raise ValueError("A product with this SKU already exists.")

#     return product


# def deactivate_product(
#     db: Session,
#     product: Product,
# ) -> Product:

#     product.is_active = False

#     db.commit()
#     db.refresh(product)

#     return product

















import uuid

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate


def create_product(
    db: Session,
    data: ProductCreate,
) -> Product:
    existing_product = (
        db.query(Product)
        .filter(Product.sku == data.sku)
        .first()
    )

    if existing_product:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A product with this SKU already exists",
        )

    product = Product(**data.model_dump())

    try:
        db.add(product)
        db.commit()
        db.refresh(product)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A product with this SKU already exists",
        )

    return product


def list_products(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    search: str | None = None,
    category: str | None = None,
    include_inactive: bool = False,
):
    query = db.query(Product)

    if not include_inactive:
        query = query.filter(Product.is_active.is_(True))

    if search:
        search_term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Product.name.ilike(search_term),
                Product.sku.ilike(search_term),
                Product.description.ilike(search_term),
                Product.brand.ilike(search_term),
            )
        )

    if category:
        query = query.filter(
            Product.category.ilike(category.strip())
        )

    return (
        query.order_by(Product.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_product(
    db: Session,
    product_id: uuid.UUID,
) -> Product:
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    return product


def update_product(
    db: Session,
    product_id: uuid.UUID,
    data: ProductUpdate,
) -> Product:
    product = get_product(db, product_id)

    updates = data.model_dump(exclude_unset=True)

    if "sku" in updates:
        existing_product = (
            db.query(Product)
            .filter(
                Product.sku == updates["sku"],
                Product.id != product_id,
            )
            .first()
        )

        if existing_product:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A product with this SKU already exists",
            )

    for field, value in updates.items():
        setattr(product, field, value)

    try:
        db.commit()
        db.refresh(product)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Product update conflicts with existing data",
        )

    return product


def deactivate_product(
    db: Session,
    product_id: uuid.UUID,
) -> Product:
    product = get_product(db, product_id)

    if not product.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Product is already deactivated",
        )

    product.is_active = False

    db.commit()
    db.refresh(product)

    return product