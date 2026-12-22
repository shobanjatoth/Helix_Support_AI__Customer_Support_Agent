
from app.agents.state import SupportAgentState
from app.services.rag_pipeline_service import run_policy_rag


def rag_node(state: SupportAgentState) -> dict:
    """
    Retrieve relevant policy documents and update agent state.
    """

    query = state.get("query", "").strip()

    if not query:
        return {
            "context": "",
            "sources": [],
            "retrieved_chunks": 0,
            "error": "Customer question cannot be empty.",
        }

    try:
        rag_result = run_policy_rag(query)

        return {
            "context": rag_result["context"],
            "sources": rag_result["sources"],
            "retrieved_chunks": rag_result["retrieved_chunks"],
            "error": "",
        }

    except Exception as exc:
        return {
            "context": "",
            "sources": [],
            "retrieved_chunks": 0,
            "error": f"RAG retrieval failed: {str(exc)}",
        }
