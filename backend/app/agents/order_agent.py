
from app.agents.state import SupportAgentState
from app.agents.order_node import order_node


def order_agent(state: SupportAgentState) -> dict:
    """
    Specialized Order Agent.

    Responsibilities:
    - Retrieve customer order information.
    - Verify order ownership through the existing order service.
    - Return structured order results.
    """

    result = order_node(state)

    order_found = result.get("order_found", False)

    agent_result = {
        "agent": "order_agent",
        "status": "completed" if order_found else "failed",
        "order_found": order_found,
        "order_lookup_status": result.get(
            "order_lookup_status",
            "unknown",
        ),
        "order_details": result.get("order_details", {}),
        "error": result.get("error", ""),
    }

    return {
        **result,
        "active_agent": "order_agent",
        "agent_results": {
            **state.get("agent_results", {}),
            "order_agent": agent_result,
        },
        "agent_status": {
            **state.get("agent_status", {}),
            "order_agent": agent_result["status"],
        },
        "agent_handoff_count": (
            state.get("agent_handoff_count", 0) + 1
        ),
    }
