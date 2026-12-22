
import pytest

from app.agents.supervisor_node import supervisor_node
from app.agents.graph import route_after_supervisor


@pytest.mark.parametrize(
    "intent,order_number,expected_decision,expected_route",
    [
        (
            "escalation",
            "",
            "delegate_to_escalation_agent",
            "escalation",
        ),
        (
            "order_lookup",
            "HELIX-ORD-0001",
            "delegate_to_order_agent",
            "order",
        ),
        (
            "delivery_tracking",
            "HELIX-ORD-0002",
            "delegate_to_order_agent",
            "order",
        ),
        (
            "order_lookup",
            "",
            "request_order_number",
            "order_response",
        ),
        (
            "delivery_tracking",
            "",
            "request_order_number",
            "order_response",
        ),
        (
            "policy_question",
            "",
            "delegate_to_policy_agent",
            "rag",
        ),
        (
            "general_support",
            "",
            "delegate_to_policy_agent",
            "rag",
        ),
    ],
)
def test_supervisor_routing(
    intent,
    order_number,
    expected_decision,
    expected_route,
):
    state = {
        "intent": intent,
        "order_number": order_number,
    }

    result = supervisor_node(state)

    assert result["supervisor_decision"] == expected_decision

    updated_state = {
        **state,
        **result,
    }

    route = route_after_supervisor(updated_state)

    assert route == expected_route
