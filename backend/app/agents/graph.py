
# from langgraph.graph import StateGraph, START, END
# from langfuse import propagate_attributes

# from app.services.observability import get_langfuse_client
# from app.agents.state import SupportAgentState
# from app.agents.intent_node import intent_node
# from app.agents.order_node import order_node
# from app.agents.order_response_node import order_response_node
# from app.agents.rag_node import rag_node
# from app.agents.llm_node import llm_node
# from app.agents.escalation_node import escalation_node


# def route_after_intent(state: SupportAgentState) -> str:
#     """Choose the next node based on the detected intent."""

#     intent = state.get("intent", "")
#     order_number = state.get("order_number", "")

#     if intent == "escalation":
#         return "escalation"

#     if intent in ("order_lookup", "delivery_tracking"):
#         if order_number:
#             return "order"

#         return "order_response"

#     return "rag"


# def build_support_graph():
#     """Build and compile the Helix Support AI workflow."""

#     workflow = StateGraph(SupportAgentState)

#     workflow.add_node("intent", intent_node)
#     workflow.add_node("order", order_node)
#     workflow.add_node("order_response", order_response_node)
#     workflow.add_node("rag", rag_node)
#     workflow.add_node("llm", llm_node)
#     workflow.add_node("escalation", escalation_node)

#     workflow.add_edge(START, "intent")

#     workflow.add_conditional_edges(
#         "intent",
#         route_after_intent,
#         {
#             "escalation": "escalation",
#             "order": "order",
#             "order_response": "order_response",
#             "rag": "rag",
#         },
#     )

#     workflow.add_edge("order", "order_response")
#     workflow.add_edge("order_response", END)

#     workflow.add_edge("rag", "llm")
#     workflow.add_edge("llm", END)

#     workflow.add_edge("escalation", END)

#     return workflow.compile()


# support_graph = build_support_graph()


# def run_support_agent(
#     query: str,
#     user_id: str = "",
#     session_id: str = "",
# ) -> dict:
#     """Execute the support workflow and record a Langfuse trace."""

#     if not query or not query.strip():
#         raise ValueError("Customer question cannot be empty.")

#     initial_state: SupportAgentState = {
#         "query": query.strip(),
#         "user_id": user_id,
#         "session_id": session_id,
#     }

#     langfuse = get_langfuse_client()

#     if langfuse is None:
#         return support_graph.invoke(initial_state)

#     attributes = {}

#     if user_id:
#         attributes["user_id"] = user_id

#     if session_id:
#         attributes["session_id"] = session_id

#     with langfuse.start_as_current_observation(
#         as_type="span",
#         name="helix-support-agent",
#         input={"query": query.strip()},
#         metadata={
#             "workflow": "customer-support",
#             "application": "Helix Support AI",
#         },
#     ) as trace:

#         with propagate_attributes(**attributes):
#             try:
#                 result = support_graph.invoke(initial_state)

#                 trace.update(
#                     output={
#                         "intent": result.get("intent"),
#                         "answer": result.get("answer"),
#                         "provider": result.get("provider"),
#                         "model": result.get("model"),
#                         "retrieved_chunks": result.get("retrieved_chunks", 0),
#                         "ticket_created": result.get("ticket_created", False),
#                         "ticket_number": result.get("ticket_number"),
#                         "order_lookup_status": result.get(
#                             "order_lookup_status"
#                         ),
#                         "error": result.get("error"),
#                     }
#                 )

#                 return result

#             except Exception as exc:
#                 trace.update(
#                     level="ERROR",
#                     status_message=type(exc).__name__,
#                 )
#                 raise

#             finally:
#                 langfuse.flush()









from langgraph.graph import StateGraph, START, END
from langfuse import propagate_attributes

from app.services.observability import get_langfuse_client
from app.agents.state import SupportAgentState
from app.agents.intent_node import intent_node
from app.agents.supervisor_node import supervisor_node
from app.agents.order_node import order_node
from app.agents.order_response_node import order_response_node
from app.agents.rag_node import rag_node
from app.agents.llm_node import llm_node
from app.agents.escalation_node import escalation_node


def route_after_supervisor(state: SupportAgentState) -> str:
    """Route the request according to the Supervisor decision."""

    decision = state.get("supervisor_decision", "")

    if decision == "delegate_to_escalation_agent":
        return "escalation"

    if decision == "delegate_to_order_agent":
        return "order"

    if decision == "request_order_number":
        return "order_response"

    return "rag"


def build_support_graph():
    """Build and compile the supervised Helix support workflow."""

    workflow = StateGraph(SupportAgentState)

    workflow.add_node("intent", intent_node)
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("order", order_node)
    workflow.add_node("order_response", order_response_node)
    workflow.add_node("rag", rag_node)
    workflow.add_node("llm", llm_node)
    workflow.add_node("escalation", escalation_node)

    workflow.add_edge(START, "intent")
    workflow.add_edge("intent", "supervisor")

    workflow.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {
            "escalation": "escalation",
            "order": "order",
            "order_response": "order_response",
            "rag": "rag",
        },
    )

    workflow.add_edge("order", "order_response")
    workflow.add_edge("order_response", END)

    workflow.add_edge("rag", "llm")
    workflow.add_edge("llm", END)

    workflow.add_edge("escalation", END)

    return workflow.compile()


support_graph = build_support_graph()


def run_support_agent(
    query: str,
    user_id: str = "",
    session_id: str = "",
) -> dict:
    """Execute the support workflow and record a Langfuse trace."""

    if not query or not query.strip():
        raise ValueError("Customer question cannot be empty.")

    initial_state: SupportAgentState = {
        "query": query.strip(),
        "user_id": user_id,
        "session_id": session_id,
    }

    langfuse = get_langfuse_client()

    if langfuse is None:
        return support_graph.invoke(initial_state)

    attributes = {}

    if user_id:
        attributes["user_id"] = user_id

    if session_id:
        attributes["session_id"] = session_id

    with langfuse.start_as_current_observation(
        as_type="span",
        name="helix-support-agent",
        input={"query": query.strip()},
        metadata={
            "workflow": "customer-support",
            "application": "Helix Support AI",
        },
    ) as trace:

        with propagate_attributes(**attributes):
            try:
                result = support_graph.invoke(initial_state)

                trace.update(
                    output={
                        "intent": result.get("intent"),
                        "supervisor_decision": result.get(
                            "supervisor_decision"
                        ),
                        "selected_agents": result.get("selected_agents"),
                        "answer": result.get("answer"),
                        "provider": result.get("provider"),
                        "model": result.get("model"),
                        "retrieved_chunks": result.get("retrieved_chunks", 0),
                        "ticket_created": result.get("ticket_created", False),
                        "ticket_number": result.get("ticket_number"),
                        "order_lookup_status": result.get(
                            "order_lookup_status"
                        ),
                        "error": result.get("error"),
                    }
                )

                return result

            except Exception as exc:
                trace.update(
                    level="ERROR",
                    status_message=type(exc).__name__,
                )
                raise

            finally:
                langfuse.flush()
