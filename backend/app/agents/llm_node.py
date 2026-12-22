
from app.agents.state import SupportAgentState
from app.services.llm_service import generate_support_response


def llm_node(state: SupportAgentState) -> dict:
    """
    Generate a customer-support response using retrieved RAG context.

    Groq is the primary provider.
    Gemini is the fallback provider.
    """

    query = state.get("query", "").strip()
    context = state.get("context", "")
    sources = state.get("sources", [])

    if not query:
        return {
            "answer": "",
            "provider": "",
            "model": "",
            "error": "Customer question cannot be empty.",
        }

    if state.get("error"):
        return {
            "answer": (
                "I'm sorry, but I couldn't retrieve the necessary "
                "support information. Please try again."
            ),
            "provider": "",
            "model": "",
        }

    try:
        response = generate_support_response(
            query=query,
            context=context,
            sources=sources,
        )

        return {
            "answer": response["answer"],
            "provider": response["provider"] or "",
            "model": response["model"] or "",
            "sources": response["sources"],
            "error": "",
        }

    except Exception as exc:
        return {
            "answer": (
                "I'm sorry, but I'm unable to generate a response "
                "right now. Please try again later."
            ),
            "provider": "",
            "model": "",
            "error": f"LLM generation failed: {str(exc)}",
        }
