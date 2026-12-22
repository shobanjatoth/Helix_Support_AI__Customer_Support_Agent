
from sqlalchemy import select

from app.agents.order_node import order_node
from app.core.database import SessionLocal
from app.models.user import User


db = SessionLocal()

try:
    customer = db.scalar(
        select(User).where(
            User.email == "ananya.sharma@example.com"
        )
    )

    if not customer:
        raise RuntimeError("Test customer not found.")

    initial_state = {
        "query": "I need details about my order.",
        "user_id": str(customer.id),
        "session_id": "test-session",
        "order_number": "HELIX-ORD-0001",
    }

finally:
    db.close()


result = order_node(initial_state)

print("\nORDER NODE TEST")
print("=" * 60)

print("Lookup status:", result["order_lookup_status"])
print("Order found:", result["order_found"])

if result["order_found"]:
    order = result["order_details"]

    print("Order number:", order["order_number"])
    print("Order status:", order["status"])
    print("Payment status:", order["payment_status"])
    print("Total amount:", order["total_amount"])

    print("\nPRODUCTS")

    for item in order["items"]:
        print(
            item["product_name"],
            "| Quantity:",
            item["quantity"],
        )

    print("\nSHIPMENTS")

    for shipment in order["shipments"]:
        print(
            shipment["carrier"],
            "|",
            shipment["status"],
        )

print("\nError:", result["error"])

assert result["order_found"], "Order lookup failed!"
assert result["order_lookup_status"] == "found"
assert result["order_details"]["order_number"] == "HELIX-ORD-0001"

print("\nORDER NODE TEST PASSED")
