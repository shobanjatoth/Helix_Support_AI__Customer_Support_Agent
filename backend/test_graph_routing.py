
from app.agents.intent_node import intent_node
from app.agents.graph import route_after_intent


test_cases = [
    {
        "query": "Show HELIX-ORD-0001 details",
        "expected_intent": "order_lookup",
        "expected_route": "order",
    },
    {
        "query": "Where is my package?",
        "expected_intent": "delivery_tracking",
        "expected_route": "order_response",
    },
    {
        "query": "I need details about my order",
        "expected_intent": "order_lookup",
        "expected_route": "order_response",
    },
    {
        "query": "What is your refund policy?",
        "expected_intent": "policy_question",
        "expected_route": "rag",
    },
    {
        "query": "How can I contact support?",
        "expected_intent": "general_support",
        "expected_route": "rag",
    },
]


print("\nLANGGRAPH ROUTING TEST")
print("=" * 60)

for case in test_cases:
    state = intent_node({"query": case["query"]})
    route = route_after_intent(state)

    print("\nQuery:", case["query"])
    print("Intent:", state["intent"])
    print("Route:", route)

    assert state["intent"] == case["expected_intent"]
    assert route == case["expected_route"]

print("\nALL ROUTING TESTS PASSED")
