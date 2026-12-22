
from app.agents.state import SupportAgentState
from app.agents.rag_node import rag_node


def policy_agent(state: SupportAgentState) -> dict:
    """
    Specialized Policy Agent.

    Responsibilities:
    - Retrieve relevant customer-support policies.
    - Collect policy context and source references.
    - Provide structured results for policy response generation.
    """

    result = rag_node(state)

    retrieval_success = not bool(result.get("error"))

    policy_result = {
        "agent": "policy_agent",
        "status": "completed" if retrieval_success else "failed",
        "context": result.get("context", ""),
        "sources": result.get("sources", []),
        "retrieved_chunks": result.get("retrieved_chunks", 0),
        "error": result.get("error", ""),
    }

    return {
        **result,
        "active_agent": "policy_agent",
        "policy_result": policy_result,
        "agent_results": {
            **state.get("agent_results", {}),
            "policy_agent": policy_result,
        },
        "agent_status": {
            **state.get("agent_status", {}),
            "policy_agent": policy_result["status"],
        },
        "agent_handoff_count": (
            state.get("agent_handoff_count", 0) + 1
        ),
    }
