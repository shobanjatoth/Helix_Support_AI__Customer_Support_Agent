

import re

from app.agents.state import SupportAgentState


ORDER_PATTERN = re.compile(
    r"\bHELIX-ORD-\d{4}\b",
    re.IGNORECASE,
)


ESCALATION_KEYWORDS = [
    "speak to a human",
    "talk to a human",
    "human agent",
    "live agent",
    "speak to an agent",
    "talk to an agent",
    "speak to someone",
    "talk to someone",
    "connect me to support",
    "connect me to an agent",
    "contact a human",
    "escalate",
    "escalation",
    "supervisor",
    "manager",
    "raise a complaint",
    "file a complaint",
    "make a complaint",
    "not satisfied",
    "not happy with this response",
    "issue is unresolved",
    "problem is unresolved",
    "still not resolved",
    "complaint against",
]


# def intent_node(state: SupportAgentState) -> dict:
#     """Classify customer intent and detect escalation requests."""

#     query = state.get("query", "").strip()
#     normalized_query = query.lower()

#     # Extract order number.
#     match = ORDER_PATTERN.search(query)

#     order_number = (
#         match.group(0).upper()
#         if match
#         else ""
#     )

#     # Explicit escalation detection.
#     escalation_detected = any(
#         keyword in normalized_query
#         for keyword in ESCALATION_KEYWORDS
#     )

#     if escalation_detected:
#         intent = "escalation"
#         escalation_required = True
#         escalation_reason = query

#     else:
#         escalation_required = False
#         escalation_reason = ""

#         # Order-related questions.
#         order_keywords = [
#             "my order",
#             "order details",
#             "order status",
#             "order number",
#             "purchase details",
#             "my purchase",
#             "invoice",
#         ]

#         # Delivery tracking questions.
#         delivery_keywords = [
#             "track my",
#             "tracking",
#             "where is my package",
#             "where is my order",
#             "delivery status",
#             "shipment status",
#             "out for delivery",
#             "courier",
#         ]

#         # Policy-related questions.
#         policy_keywords = [
#             "refund policy",
#             "return policy",
#             "return",
#             "refund",
#             "cancellation policy",
#             "cancel my order",
#             "compensation",
#             "warranty",
#             "shipping policy",
#             "payment methods",
#         ]

#         if order_number or any(
#             keyword in normalized_query
#             for keyword in order_keywords
#         ):
#             intent = "order_lookup"

#         elif any(
#             keyword in normalized_query
#             for keyword in delivery_keywords
#         ):
#             intent = "delivery_tracking"

#         elif any(
#             keyword in normalized_query
#             for keyword in policy_keywords
#         ):
#             intent = "policy_question"

#         else:
#             intent = "general_support"

#     return {
#         "intent": intent,
#         "order_number": order_number,
#         "escalation_required": escalation_required,
#         "escalation_reason": escalation_reason,
#     }


def intent_node(state: SupportAgentState) -> dict:
    """Classify customer intent and detect escalation requests."""

    query = state.get("query", "").strip()
    normalized_query = query.lower()

    match = ORDER_PATTERN.search(query)

    order_number = (
        match.group(0).upper()
        if match
        else ""
    )

    escalation_detected = any(
        keyword in normalized_query
        for keyword in ESCALATION_KEYWORDS
    )

    if escalation_detected:
        intent = "escalation"
        escalation_required = True
        escalation_reason = query

    else:
        escalation_required = False
        escalation_reason = ""

        order_keywords = [
            "my order",
            "order details",
            "order status",
            "order number",
            "purchase details",
            "my purchase",
            "invoice",
        ]

        delivery_keywords = [
            "track my",
            "tracking",
            "where is my package",
            "where is my order",
            "delivery status",
            "shipment status",
            "out for delivery",
            "courier",
        ]

        policy_keywords = [
            "refund policy",
            "return policy",
            "return",
            "refund",
            "cancellation policy",
            "cancel my order",
            "compensation",
            "warranty",
            "shipping policy",
            "payment methods",
            "delivery delay",
            "delayed delivery",
            "late delivery",
            "delivery delayed",
        ]

        if order_number:
            intent = "order_lookup"

        elif any(
            keyword in normalized_query
            for keyword in policy_keywords
        ):
            intent = "policy_question"

        elif any(
            keyword in normalized_query
            for keyword in delivery_keywords
        ):
            intent = "delivery_tracking"

        elif any(
            keyword in normalized_query
            for keyword in order_keywords
        ):
            intent = "order_lookup"

        else:
            intent = "general_support"

    return {
        "intent": intent,
        "order_number": order_number,
        "escalation_required": escalation_required,
        "escalation_reason": escalation_reason,
    }
