
from app.core.database import SessionLocal
from app.models.user import User
from app.services.order_service import get_order_details

TEST_EMAIL = "ananya.sharma@example.com"
TEST_ORDER = "HELIX-ORD-0001"

db = SessionLocal()

try:
    # Find the authenticated test customer.
    customer = db.query(User).filter(
        User.email == TEST_EMAIL
    ).first()

    if not customer:
        raise RuntimeError("Test customer not found.")

    # Test order lookup.
    result = get_order_details(
        db=db,
        current_user=customer,
        order_number=TEST_ORDER,
    )

    print("\nORDER SERVICE TEST")
    print("=" * 60)

    if result is None:
        print("Order not found.")
    else:
        print("Order:", result["order_number"])
        print("Status:", result["status"])
        print("Payment:", result["payment_status"])
        print("Total:", result["total_amount"])

        print("\nPRODUCTS")
        for item in result["items"]:
            print(
                item["product_name"],
                "| Quantity:", item["quantity"],
                "| Subtotal:", item["subtotal"],
            )

        print("\nSHIPMENTS")
        for shipment in result["shipments"]:
            print(
                "Carrier:", shipment["carrier"],
                "| Status:", shipment["status"],
                "| Tracking:", shipment["tracking_number"],
            )

            for event in shipment["events"]:
                print(
                    "  -",
                    event["status"],
                    "|",
                    event["location"],
                )

    assert result is not None, "Order lookup failed!"
    assert result["order_number"] == TEST_ORDER

    # Test customer ownership protection.
    another_customer = db.query(User).filter(
        User.email == "arjun.reddy@example.com"
    ).first()

    if not another_customer:
        raise RuntimeError("Second test customer not found.")

    unauthorized_result = get_order_details(
        db=db,
        current_user=another_customer,
        order_number=TEST_ORDER,
    )

    assert unauthorized_result is None, (
        "SECURITY FAILURE: Another customer accessed this order!"
    )

    print("\nOWNERSHIP TEST PASSED")
    print("Another customer cannot access this order.")

    print("\nORDER SERVICE TEST PASSED")

finally:
    db.close()
