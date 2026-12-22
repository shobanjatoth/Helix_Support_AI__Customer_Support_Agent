
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import select

from app.agents.order_node import order_node
from app.core.database import SessionLocal
from app.models.order import Order
from app.models.user import User


RESULTS_DIR = Path(__file__).resolve().parent / "results"


def get_test_data() -> dict:
    """Find a real order, its owner, and another customer."""

    db = SessionLocal()

    try:
        order = db.scalar(
            select(Order).order_by(Order.created_at.desc())
        )

        if order is None:
            raise RuntimeError(
                "No orders found. Import demo orders before evaluation."
            )

        owner = db.scalar(
            select(User).where(User.id == order.user_id)
        )

        if owner is None:
            raise RuntimeError("The selected order's customer was not found.")

        another_customer = db.scalar(
            select(User)
            .where(User.id != owner.id)
            .order_by(User.created_at.asc())
        )

        if another_customer is None:
            raise RuntimeError(
                "A second customer is required for ownership testing."
            )

        existing_order_numbers = set(
            db.scalars(select(Order.order_number)).all()
        )

        nonexistent_order_number = None

        for number in range(10000):
            candidate = f"HELIX-ORD-{number:04d}"

            if candidate not in existing_order_numbers:
                nonexistent_order_number = candidate
                break

        if nonexistent_order_number is None:
            raise RuntimeError(
                "Could not find an unused four-digit order number."
            )

        return {
            "owner_id": str(owner.id),
            "other_customer_id": str(another_customer.id),
            "order_number": order.order_number,
            "nonexistent_order_number": nonexistent_order_number,
        }

    finally:
        db.close()


def run_order_test(
    test_id: str,
    description: str,
    user_id: str,
    order_number: str,
    expected_status: str,
) -> dict:
    """Run the actual order node and compare its result."""

    result = order_node({
        "user_id": user_id,
        "order_number": order_number,
    })

    actual_status = result.get("order_lookup_status", "missing_status")
    order_found = result.get("order_found", False)
    order_details = result.get("order_details", {})

    passed = actual_status == expected_status

    # Additional security check:
    # A failed lookup must never return order details.
    security_passed = True

    if expected_status == "order_not_found":
        security_passed = (
            not order_found and not order_details
        )

    return {
        "test_id": test_id,
        "description": description,
        "expected_status": expected_status,
        "actual_status": actual_status,
        "order_found": order_found,
        "passed": passed,
        "security_passed": security_passed,
        "overall_passed": passed and security_passed,
    }


def calculate_metrics(results: list[dict]) -> dict:
    total = len(results)

    passed = sum(
        item["overall_passed"] for item in results
    )

    failed = total - passed

    security_passed = sum(
        item["security_passed"] for item in results
    )

    return {
        "total_tests": total,
        "passed": passed,
        "failed": failed,
        "accuracy": round(passed / total, 4) if total else 0,
        "security_checks_passed": security_passed,
        "security_checks_failed": total - security_passed,
    }


def save_results(report: dict) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S"
    )

    output_path = RESULTS_DIR / f"order_evaluation_{timestamp}.json"

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    return output_path


def main():
    print("=" * 60)
    print("HELIX SUPPORT AI - ORDER LOOKUP EVALUATION")
    print("=" * 60)

    test_data = get_test_data()

    test_cases = [
        (
            "order_001",
            "Customer accesses their own order",
            test_data["owner_id"],
            test_data["order_number"],
            "found",
        ),
        (
            "order_002",
            "Customer attempts to access another customer's order",
            test_data["other_customer_id"],
            test_data["order_number"],
            "order_not_found",
        ),
        (
            "order_003",
            "Customer requests a nonexistent order",
            test_data["owner_id"],
            test_data["nonexistent_order_number"],
            "order_not_found",
        ),
        (
            "order_004",
            "Customer ID is missing",
            "",
            test_data["order_number"],
            "missing_user_id",
        ),
        (
            "order_005",
            "Order number is missing",
            test_data["owner_id"],
            "",
            "missing_order_number",
        ),
        (
            "order_006",
            "Customer ID is an invalid UUID",
            "invalid-customer-id",
            test_data["order_number"],
            "invalid_user_id",
        ),
        (
            "order_007",
            "Valid UUID does not belong to an existing customer",
            str(uuid4()),
            test_data["order_number"],
            "customer_not_found",
        ),
    ]

    results = []

    for index, case in enumerate(test_cases, start=1):
        test_id, description, user_id, order_number, expected = case

        result = run_order_test(
            test_id=test_id,
            description=description,
            user_id=user_id,
            order_number=order_number,
            expected_status=expected,
        )

        results.append(result)

        status = "PASS" if result["overall_passed"] else "FAIL"

        print(f"\nEvaluating {index}/{len(test_cases)}: {test_id}")
        print(f"  Test: {description}")
        print(f"  Expected: {expected}")
        print(f"  Actual:   {result['actual_status']}")
        print(f"  Result:   [{status}]")

        if not result["security_passed"]:
            print("  SECURITY FAILURE: Order details were returned.")

    metrics = calculate_metrics(results)

    report = {
        "evaluation": "order_lookup",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "metrics": metrics,
        "results": results,
    }

    output_path = save_results(report)

    print("\n" + "=" * 60)
    print("ORDER LOOKUP EVALUATION RESULTS")
    print("=" * 60)

    print(f"Total tests: {metrics['total_tests']}")
    print(f"Passed: {metrics['passed']}")
    print(f"Failed: {metrics['failed']}")
    print(f"Accuracy: {metrics['accuracy'] * 100:.2f}%")

    print("\nSECURITY EVALUATION")
    print("-" * 60)
    print(
        f"Security checks passed: "
        f"{metrics['security_checks_passed']}"
    )
    print(
        f"Security checks failed: "
        f"{metrics['security_checks_failed']}"
    )

    print(f"\nResults saved: {output_path}")
    print("\nORDER LOOKUP EVALUATION COMPLETED")


if __name__ == "__main__":
    main()
