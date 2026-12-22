
from app.agents.order_response_node import order_response_node


print("\nORDER RESPONSE NODE TEST")
print("=" * 60)

# Test missing order number
result = order_response_node({
    "query": "Where is my order?"
})

print("\nMISSING ORDER NUMBER")
print(result["answer"])

assert "order number" in result["answer"].lower()

# Test order not found
result = order_response_node({
    "query": "Show my order",
    "order_number": "HELIX-ORD-9999",
    "order_found": False,
    "order_lookup_status": "order_not_found",
})

print("\nORDER NOT FOUND")
print(result["answer"])

assert "couldn't find" in result["answer"].lower()

# Test successful order lookup
result = order_response_node({
    "query": "Show my order",
    "order_number": "HELIX-ORD-0001",
    "order_found": True,
    "order_lookup_status": "found",
    "order_details": {
        "order_number": "HELIX-ORD-0001",
        "status": "delivered",
        "payment_status": "paid",
        "payment_method": "card",
        "total_amount": 264.0,
        "items": [
            {
                "product_name": "Laptop Stand",
                "quantity": 1,
            },
            {
                "product_name": "Wireless Mouse",
                "quantity": 1,
            },
        ],
        "shipments": [
            {
                "carrier": "BlueDart",
                "tracking_number": "HLXTRK000001",
                "status": "delivered",
            }
        ],
    },
})

print("\nSUCCESSFUL ORDER LOOKUP")
print(result["answer"])

assert "HELIX-ORD-0001" in result["answer"]
assert "Laptop Stand" in result["answer"]
assert "BlueDart" in result["answer"]

print("\nORDER RESPONSE NODE TEST PASSED")
