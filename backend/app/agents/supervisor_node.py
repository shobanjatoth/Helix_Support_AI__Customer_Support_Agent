
from app.agents.state import SupportAgentState


def supervisor_node(state: SupportAgentState) -> dict:
    """
    Supervisor Agent.

    Evaluates the classified customer request and delegates
    it to the appropriate specialized agent.
    """

    intent = state.get("intent", "")
    order_number = state.get("order_number", "")

    selected_agents: list[str] = []
    decision = ""
    active_agent = ""

    if intent == "escalation":
        decision = "delegate_to_escalation_agent"
        active_agent = "escalation_agent"
        selected_agents = ["escalation_agent"]

    elif intent in ("order_lookup", "delivery_tracking"):
        if order_number:
            decision = "delegate_to_order_agent"
            active_agent = "order_agent"
            selected_agents = ["order_agent", "response_agent"]
        else:
            decision = "request_order_number"
            active_agent = "response_agent"
            selected_agents = ["response_agent"]

    else:
        decision = "delegate_to_policy_agent"
        active_agent = "policy_agent"
        selected_agents = ["policy_agent", "response_agent"]

    return {
        "supervisor_decision": decision,
        "selected_agents": selected_agents,
        "active_agent": active_agent,
        "agent_handoff_count": 0,
        "agent_status": {
            agent: "pending"
            for agent in selected_agents
        },
    }
