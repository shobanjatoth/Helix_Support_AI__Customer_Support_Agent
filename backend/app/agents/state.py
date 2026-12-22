



# from typing import Any, TypedDict


# class SupportAgentState(TypedDict, total=False):
#     """Shared state for the Helix Support AI workflow."""

#     # Customer and conversation information
#     query: str
#     user_id: str
#     session_id: str

#     # Request classification
#     intent: str
#     order_number: str

#     # RAG information
#     context: str
#     sources: list[dict[str, Any]]
#     retrieved_chunks: int

#     # LLM response
#     answer: str
#     provider: str
#     model: str

#     # Order lookup information
#     order_id: str
#     order_details: dict[str, Any]
#     order_found: bool
#     order_lookup_status: str

#     # Ticket escalation information
#     escalation_required: bool
#     escalation_reason: str
#     ticket_created: bool
#     ticket_id: str
#     ticket_number: str
#     ticket_status: str
#     ticket_priority: str
#     assigned_agent_id: str | None

#     # Support tool information
#     tool_result: dict[str, Any]

#     # Workflow error information
#     error: str










from typing import Any, TypedDict


class SupportAgentState(TypedDict, total=False):
    """Shared state for the Helix multi-agent support system."""

    # Customer and conversation information
    query: str
    user_id: str
    session_id: str

    # Request classification
    intent: str
    order_number: str

    # Supervisor agent
    supervisor_decision: str
    selected_agents: list[str]
    active_agent: str
    agent_handoff_count: int

    # Individual agent results
    agent_results: dict[str, Any]
    agent_status: dict[str, str]

    # Order agent information
    order_id: str
    order_details: dict[str, Any]
    order_found: bool
    order_lookup_status: str

    # Policy agent information
    context: str
    sources: list[dict[str, Any]]
    retrieved_chunks: int
    policy_result: dict[str, Any]

    # Refund agent information
    refund_eligibility: str
    refund_reason: str
    refund_result: dict[str, Any]

    # Escalation agent information
    escalation_required: bool
    escalation_reason: str
    ticket_created: bool
    ticket_id: str
    ticket_number: str
    ticket_status: str
    ticket_priority: str
    assigned_agent_id: str | None

    # Response quality agent
    review_passed: bool
    review_feedback: str
    review_attempts: int

    # Final response
    answer: str
    final_answer: str
    provider: str
    model: str

    # Support tool information
    tool_result: dict[str, Any]

    # Workflow errors
    error: str
