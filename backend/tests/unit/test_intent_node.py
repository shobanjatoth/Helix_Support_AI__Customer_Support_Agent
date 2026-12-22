
import pytest

from app.agents.intent_node import intent_node


@pytest.mark.parametrize(
    ("query", "expected_intent"),
    [
        (
            "My order delivery is delayed. Can I receive compensation?",
            "policy_question",
        ),
        (
            "What is your refund policy?",
            "policy_question",
        ),
        (
            "Please check HELIX-ORD-0001",
            "order_lookup",
        ),
        (
            "Where is my package? I need tracking information.",
            "delivery_tracking",
        ),
        (
            "I want to speak to a human agent.",
            "escalation",
        ),
        (
            "How can I contact customer support?",
            "general_support",
        ),
    ],
)
def test_intent_classification(query, expected_intent):
    result = intent_node({"query": query})

    assert result["intent"] == expected_intent


def test_order_number_is_extracted():
    result = intent_node(
        {"query": "Please check helix-ord-0001"}
    )

    assert result["order_number"] == "HELIX-ORD-0001"


def test_escalation_flags_are_set():
    result = intent_node(
        {"query": "Please connect me to a human agent"}
    )

    assert result["intent"] == "escalation"
    assert result["escalation_required"] is True
    assert result["escalation_reason"] == (
        "Please connect me to a human agent"
    )


def test_non_escalation_has_empty_escalation_fields():
    result = intent_node(
        {"query": "What is your refund policy?"}
    )

    assert result["escalation_required"] is False
    assert result["escalation_reason"] == ""
