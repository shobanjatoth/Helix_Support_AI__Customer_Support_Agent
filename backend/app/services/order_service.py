

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.user import User
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.shipment import Shipment


def get_order_details(
    db: Session,
    current_user: User,
    order_number: str,
) -> dict | None:
    """
    Retrieve order details belonging to the authenticated user.

    Returns None when the order does not exist or does not
    belong to the authenticated user.
    """

    if not order_number or not order_number.strip():
        raise ValueError("Order number cannot be empty.")

    order_number = order_number.strip()

    statement = (
        select(Order)
        .options(
            selectinload(Order.items).selectinload(
                OrderItem.product
            ),
            selectinload(Order.shipments).selectinload(
                Shipment.events
            ),
        )
        .where(
            Order.order_number == order_number,
            Order.user_id == current_user.id,
        )
    )

    order = db.scalar(statement)

    if not order:
        return None

    return {
        "id": str(order.id),
        "order_number": order.order_number,
        "status": order.status,
        "payment_status": order.payment_status,
        "payment_method": order.payment_method,
        "subtotal": float(order.subtotal),
        "shipping_fee": float(order.shipping_fee),
        "total_amount": float(order.total_amount),
        "created_at": (
            order.created_at.isoformat()
            if order.created_at else None
        ),
        "items": [
            
                {
    "id": str(item.id),
    "product_name": item.product.name,
    "sku": item.product.sku,
    "quantity": item.quantity,
    "unit_price": float(item.unit_price),
    "subtotal": float(item.subtotal),
}
                
            for item in order.items
        ],
        "shipments": [
            {
                "tracking_number": shipment.tracking_number,
                "carrier": shipment.carrier,
                "status": shipment.status,
                "shipped_at": (
                    shipment.shipped_at.isoformat()
                    if shipment.shipped_at else None
                ),
                "estimated_delivery_at": (
                    shipment.estimated_delivery_at.isoformat()
                    if shipment.estimated_delivery_at else None
                ),
                "delivered_at": (
                    shipment.delivered_at.isoformat()
                    if shipment.delivered_at else None
                ),
                "events": [
                    {
                        "status": event.status,
                        "location": event.location,
                        "description": event.description,
                        "event_time": event.event_time.isoformat(),
                    }
                    for event in shipment.events
                ],
            }
            for shipment in order.shipments
        ],
    }

