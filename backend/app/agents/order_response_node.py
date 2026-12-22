
from app.agents.state import SupportAgentState


def order_response_node(state: SupportAgentState) -> dict:
    """Generate a customer-friendly response from verified order data."""

    order_number = state.get("order_number", "")
    order_found = state.get("order_found", False)
    lookup_status = state.get("order_lookup_status", "")

    if not order_number:
        return {
            "answer": (
                "I'd be happy to help with your order. "
                "Please share your order number, such as "
                "HELIX-ORD-0001, so I can check the details."
            ),
            "provider": "system",
            "model": "order-response",
            "sources": [],
            "retrieved_chunks": 0,
        }

    if not order_found:
        return {
            "answer": (
                f"I couldn't find order {order_number} "
                "under your account. Please check the order number "
                "and try again."
            ),
            "provider": "system",
            "model": "order-response",
            "sources": [],
            "retrieved_chunks": 0,
        }

    order = state.get("order_details", {})

    lines = [
        f"Here are the details for order {order.get('order_number', order_number)}:",
        "",
        f"Order status: {order.get('status', 'Not available')}",
        f"Payment status: {order.get('payment_status', 'Not available')}",
        f"Payment method: {order.get('payment_method', 'Not available')}",
        f"Total amount: ₹{order.get('total_amount', 0):.2f}",
        "",
        "Items:",
    ]

    for item in order.get("items", []):
        lines.append(
            f"- {item['product_name']} "
            f"(Quantity: {item['quantity']})"
        )

    shipments = order.get("shipments", [])

    if shipments:
        lines.extend(["", "Shipment details:"])

        for shipment in shipments:
            lines.append(
                f"- Carrier: {shipment.get('carrier', 'Not available')}"
            )
            lines.append(
                f"  Tracking number: "
                f"{shipment.get('tracking_number', 'Not available')}"
            )
            lines.append(
                f"  Shipment status: "
                f"{shipment.get('status', 'Not available')}"
            )

    return {
        "answer": "\n".join(lines),
        "provider": "system",
        "model": "order-response",
        "sources": [],
        "retrieved_chunks": 0,
        "error": "",
    }
