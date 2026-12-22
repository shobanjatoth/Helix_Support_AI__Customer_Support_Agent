
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import func, select

from app.agents.escalation_node import (
    escalation_node,
    detect_ticket_category,
)
from app.core.database import SessionLocal
from app.models.chat_session import ChatSession
from app.models.order import Order
from app.models.ticket import Ticket
from app.models.user import User


RESULTS_DIR = Path(__file__).resolve().parent / "results"


def get_test_data() -> dict:
    """Find an active customer, their order, and another customer's order."""

    db = SessionLocal()

    try:
        customer = db.scalar(
            select(User)
            .join(Order, Order.user_id == User.id)
            .where(
                User.role == "customer",
                User.is_active.is_(True),
            )
            .order_by(User.created_at.asc())
        )

        if customer is None:
            raise RuntimeError(
                "No active customer with an existing order was found."
            )

        own_order = db.scalar(
            select(Order)
            .where(Order.user_id == customer.id)
            .order_by(Order.created_at.desc())
        )

        foreign_order = db.scalar(
            select(Order)
            .where(Order.user_id != customer.id)
            .order_by(Order.created_at.desc())
        )

        if own_order is None:
            raise RuntimeError("Customer's order was not found.")

        if foreign_order is None:
            raise RuntimeError(
                "Another customer's order is required for ownership testing."
            )

        return {
            "customer_id": str(customer.id),
            "own_order_id": str(own_order.id),
            "own_order_number": own_order.order_number,
            "foreign_order_number": foreign_order.order_number,
        }

    finally:
        db.close()


def create_test_session(customer_id: str) -> str:
    """Create an isolated temporary chat session."""

    db = SessionLocal()

    try:
        session = ChatSession(
            user_id=UUID(customer_id),
            title="Escalation Evaluation Test",
            status="active",
        )

        db.add(session)
        db.commit()
        db.refresh(session)

        return str(session.id)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def count_tickets_for_session(session_id: str) -> int:
    """Return the number of tickets associated with a chat session."""

    db = SessionLocal()

    try:
        return db.scalar(
            select(func.count())
            .select_from(Ticket)
            .where(Ticket.chat_session_id == UUID(session_id))
        ) or 0

    finally:
        db.close()


def get_ticket(ticket_id: str | None) -> dict | None:
    """Retrieve ticket fields needed by the evaluator."""

    if not ticket_id:
        return None

    db = SessionLocal()

    try:
        ticket = db.scalar(
            select(Ticket).where(Ticket.id == UUID(ticket_id))
        )

        if ticket is None:
            return None

        return {
            "id": str(ticket.id),
            "customer_id": str(ticket.customer_id),
            "assigned_agent_id": (
                str(ticket.assigned_agent_id)
                if ticket.assigned_agent_id
                else None
            ),
            "order_id": (
                str(ticket.order_id)
                if ticket.order_id
                else None
            ),
            "status": ticket.status,
        }

    finally:
        db.close()


def run_category_tests() -> list[dict]:
    """Evaluate ticket category classification."""

    cases = [
        ("Delivery delay", "My delivery is delayed", "delivery"),
        ("Refund request", "I need a refund", "refund"),
        ("Payment issue", "I was charged twice", "payment"),
        ("Product issue", "My product is damaged", "product"),
        ("General issue", "I need some assistance", "general"),
    ]

    results = []

    for name, query, expected in cases:
        actual = detect_ticket_category(query)

        results.append({
            "test": name,
            "expected": expected,
            "actual": actual,
            "passed": actual == expected,
        })

    return results


def run_missing_information_tests() -> list[dict]:
    """Verify escalation is rejected when identity/session is missing."""

    cases = [
        {
            "name": "Missing customer ID",
            "state": {
                "user_id": "",
                "session_id": str(uuid4()),
                "query": "I want human support",
            },
        },
        {
            "name": "Missing chat session ID",
            "state": {
                "user_id": str(uuid4()),
                "session_id": "",
                "query": "I want human support",
            },
        },
    ]

    results = []

    for case in cases:
        output = escalation_node(case["state"])

        passed = output.get("ticket_created") is False

        results.append({
            "test": case["name"],
            "ticket_created": output.get("ticket_created"),
            "error": output.get("error"),
            "passed": passed,
        })

    return results


def run_escalation_tests(test_data: dict) -> list[dict]:
    """Evaluate actual ticket creation, reuse, assignment, and security."""

    customer_id = test_data["customer_id"]
    own_order_number = test_data["own_order_number"]
    own_order_id = test_data["own_order_id"]
    foreign_order_number = test_data["foreign_order_number"]

    temporary_session_ids = []
    results = []

    try:
        # -------------------------------------------------
        # Test 1: New escalation ticket creation.
        # -------------------------------------------------

        session_id = create_test_session(customer_id)
        temporary_session_ids.append(session_id)

        first_output = escalation_node({
            "user_id": customer_id,
            "session_id": session_id,
            "query": (
                "I want to speak to a human agent "
                "about my delayed delivery."
            ),
            "order_number": own_order_number,
        })

        first_ticket_id = first_output.get("ticket_id")
        ticket = get_ticket(first_ticket_id)

        creation_passed = (
            first_output.get("ticket_created") is True
            and ticket is not None
            and first_output.get("ticket_number") is not None
        )

        results.append({
            "test": "New escalation ticket creation",
            "passed": creation_passed,
            "ticket_number": first_output.get("ticket_number"),
            "error": first_output.get("error"),
        })

        # -------------------------------------------------
        # Test 2: Customer ownership.
        # -------------------------------------------------

        ownership_passed = (
            ticket is not None
            and ticket["customer_id"] == customer_id
        )

        results.append({
            "test": "Ticket associated with correct customer",
            "passed": ownership_passed,
        })

        # -------------------------------------------------
        # Test 3: Order association.
        # -------------------------------------------------

        order_association_passed = (
            ticket is not None
            and ticket["order_id"] == own_order_id
        )

        results.append({
            "test": "Ticket associated with correct order",
            "passed": order_association_passed,
        })

        # -------------------------------------------------
        # Test 4: Active agent assignment.
        # -------------------------------------------------

        assignment_passed = False
        assignment_details = "Ticket was not created."

        if ticket is not None:
            db = SessionLocal()

            try:
                active_agent_exists = db.scalar(
                    select(User.id).where(
                        User.role == "support_agent",
                        User.is_active.is_(True),
                    ).limit(1)
                )

                assigned_agent_id = ticket["assigned_agent_id"]

                if assigned_agent_id is None:
                    assignment_passed = active_agent_exists is None
                    assignment_details = (
                        "No active agent available; ticket remains unassigned."
                    )

                else:
                    assigned_agent = db.scalar(
                        select(User).where(
                            User.id == UUID(assigned_agent_id),
                            User.role == "support_agent",
                            User.is_active.is_(True),
                        )
                    )

                    assignment_passed = assigned_agent is not None

                    assignment_details = (
                        "Assigned to an active support agent."
                        if assigned_agent
                        else "Assigned agent is invalid or inactive."
                    )

            finally:
                db.close()

        results.append({
            "test": "Active support agent assignment",
            "passed": assignment_passed,
            "details": assignment_details,
        })

        # -------------------------------------------------
        # Test 5: Existing ticket reuse.
        # -------------------------------------------------

        second_output = escalation_node({
            "user_id": customer_id,
            "session_id": session_id,
            "query": "I still need help from a human agent.",
            "order_number": own_order_number,
        })

        second_ticket_id = second_output.get("ticket_id")
        response_text = second_output.get("answer", "").lower()

        reuse_message_present = (
            "already have an active support ticket" in response_text
            or "retrieved your existing ticket" in response_text
        )

        reuse_passed = (
            second_output.get("ticket_created") is True
            and second_ticket_id == first_ticket_id
            and reuse_message_present
        )

        results.append({
            "test": "Existing ticket reuse",
            "passed": reuse_passed,
            "first_ticket_id": first_ticket_id,
            "second_ticket_id": second_ticket_id,
            "reuse_message_present": reuse_message_present,
            "error": second_output.get("error"),
        })

        # -------------------------------------------------
        # Test 6: Duplicate ticket prevention.
        # -------------------------------------------------

        ticket_count = count_tickets_for_session(session_id)

        duplicate_passed = ticket_count == 1

        results.append({
            "test": "Duplicate ticket prevention",
            "passed": duplicate_passed,
            "tickets_in_session": ticket_count,
        })

        # -------------------------------------------------
        # Test 7: Reject another customer's order.
        # -------------------------------------------------

        foreign_session_id = create_test_session(customer_id)
        temporary_session_ids.append(foreign_session_id)

        foreign_output = escalation_node({
            "user_id": customer_id,
            "session_id": foreign_session_id,
            "query": "I want a human agent about this order.",
            "order_number": foreign_order_number,
        })

        foreign_ticket_count = count_tickets_for_session(
            foreign_session_id
        )

        foreign_order_passed = (
            foreign_output.get("ticket_created") is False
            and foreign_ticket_count == 0
        )

        results.append({
            "test": "Reject another customer's order",
            "passed": foreign_order_passed,
            "tickets_created": foreign_ticket_count,
            "error": foreign_output.get("error"),
        })

    finally:
        # Delete only records created by this evaluator.
        db = SessionLocal()

        try:
            for session_id in temporary_session_ids:
                db.query(Ticket).filter(
                    Ticket.chat_session_id == UUID(session_id)
                ).delete(synchronize_session=False)

                db.query(ChatSession).filter(
                    ChatSession.id == UUID(session_id)
                ).delete(synchronize_session=False)

            db.commit()

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()

    return results


def summarize(results: list[dict]) -> dict:
    total = len(results)
    passed = sum(item["passed"] for item in results)

    return {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "accuracy": round(passed / total, 4) if total else 0,
    }


def save_report(report: dict) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S"
    )

    output_path = (
        RESULTS_DIR / f"escalation_evaluation_{timestamp}.json"
    )

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    return output_path


def print_section(title: str, results: list[dict]) -> dict:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

    for item in results:
        status = "PASS" if item["passed"] else "FAIL"

        print(f"\n{item['test']}: [{status}]")

        for key, value in item.items():
            if key not in ("test", "passed"):
                print(f"  {key}: {value}")

    metrics = summarize(results)

    print("\nSummary:")
    print(f"  Total: {metrics['total']}")
    print(f"  Passed: {metrics['passed']}")
    print(f"  Failed: {metrics['failed']}")
    print(f"  Accuracy: {metrics['accuracy'] * 100:.2f}%")

    return metrics


def main():
    print("=" * 60)
    print("HELIX SUPPORT AI - ESCALATION EVALUATION")
    print("=" * 60)

    test_data = get_test_data()

    category_results = run_category_tests()
    information_results = run_missing_information_tests()
    escalation_results = run_escalation_tests(test_data)

    category_metrics = print_section(
        "TICKET CATEGORY EVALUATION",
        category_results,
    )

    information_metrics = print_section(
        "MISSING INFORMATION EVALUATION",
        information_results,
    )

    escalation_metrics = print_section(
        "TICKET WORKFLOW EVALUATION",
        escalation_results,
    )

    all_results = (
        category_results
        + information_results
        + escalation_results
    )

    overall_metrics = summarize(all_results)

    report = {
        "evaluation": "escalation",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "overall_metrics": overall_metrics,
        "category_metrics": category_metrics,
        "information_metrics": information_metrics,
        "escalation_metrics": escalation_metrics,
        "category_results": category_results,
        "information_results": information_results,
        "escalation_results": escalation_results,
    }

    output_path = save_report(report)

    print("\n" + "=" * 60)
    print("OVERALL ESCALATION EVALUATION")
    print("=" * 60)

    print(f"Total tests: {overall_metrics['total']}")
    print(f"Passed: {overall_metrics['passed']}")
    print(f"Failed: {overall_metrics['failed']}")
    print(f"Accuracy: {overall_metrics['accuracy'] * 100:.2f}%")

    print(f"\nResults saved: {output_path}")
    print("\nESCALATION EVALUATION COMPLETED")


if __name__ == "__main__":
    main()
