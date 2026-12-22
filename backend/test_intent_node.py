
from app.agents.intent_node import intent_node


test_cases = [
    (
        "I need details about my order",
        "order_lookup",
    ),
    (
        "Where is my package?",
        "delivery_tracking",
    ),
    (
        "What is your refund policy?",
        "policy_question",
    ),
    (
        "How can I contact support?",
        "general_support",
    ),
    (
        "Show HELIX-ORD-0001 details",
        "order_lookup",
    ),
]


print("\nINTENT NODE TEST")
print("=" * 60)

for query, expected_intent in test_cases:

    result = intent_node({
        "query": query,
    })

    print("\nQuery:", query)
    print("Intent:", result["intent"])
    print("Order number:", result["order_number"] or "Not provided")

    assert result["intent"] == expected_intent

print("\nALL INTENT TESTS PASSED")
