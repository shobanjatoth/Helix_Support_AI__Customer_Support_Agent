
import json
from datetime import datetime, timezone
from pathlib import Path

from app.agents.graph import route_after_intent
from app.agents.intent_node import intent_node
from evaluation.dataset_loader import load_evaluation_cases


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"

SUPPORTED_INTENTS = {
    "order_lookup",
    "delivery_tracking",
    "policy_question",
    "general_support",
    "escalation",
}


# ---------------------------------------------------------
# EXPECTED INTENT
# ---------------------------------------------------------

def get_expected_intent(case: dict) -> str:
    expected = case.get("expected_intent", "")
    return str(expected).strip().lower()


# ---------------------------------------------------------
# EXPECTED GRAPH ROUTE
# ---------------------------------------------------------

def get_expected_route(case: dict, actual_output: dict) -> str:
    """Determine the expected graph node from expected intent."""

    expected_intent = get_expected_intent(case)
    order_number = actual_output.get("order_number", "")

    if expected_intent == "escalation":
        return "escalation"

    if expected_intent in ("order_lookup", "delivery_tracking"):
        return "order" if order_number else "order_response"

    return "rag"


# ---------------------------------------------------------
# INTENT AND ROUTING EVALUATION
# ---------------------------------------------------------

def evaluate_intent(case: dict) -> dict:
    """Evaluate intent classification and graph routing."""

    query = case.get("question", "").strip()
    expected_intent = get_expected_intent(case)
    case_id = case.get("id", "unknown")

    if not query:
        return {
            "test_case_id": case_id,
            "status": "error",
            "reason": "Missing customer question.",
        }

    if expected_intent not in SUPPORTED_INTENTS:
        return {
            "test_case_id": case_id,
            "status": "error",
            "reason": f"Invalid expected intent: {expected_intent}",
        }

    # Execute the real intent classifier once.
    actual_output = intent_node({"query": query})

    actual_intent = actual_output.get("intent", "")

    intent_passed = actual_intent == expected_intent

    # Execute the real conditional routing function.
    actual_node = route_after_intent(actual_output)

    expected_node = get_expected_route(
        case,
        actual_output,
    )

    tool_selection_passed = actual_node == expected_node

    return {
        "test_case_id": case_id,
        "question": query,

        "expected_intent": expected_intent,
        "actual_intent": actual_intent,
        "intent_passed": intent_passed,

        "escalation_required": actual_output.get(
            "escalation_required",
            False,
        ),

        "order_number": actual_output.get(
            "order_number",
            "",
        ),

        "expected_node": expected_node,
        "actual_node": actual_node,
        "tool_selection_passed": tool_selection_passed,

        "status": "success",
    }


# ---------------------------------------------------------
# INTENT CLASSIFICATION METRICS
# ---------------------------------------------------------

def calculate_intent_metrics(results: list[dict]) -> dict:
    """Calculate accuracy, precision, recall and F1."""

    valid_results = [
        result
        for result in results
        if result.get("status") == "success"
    ]

    total = len(valid_results)

    if total == 0:
        raise ValueError("No valid intent evaluation results.")

    correct = sum(
        result["intent_passed"]
        for result in valid_results
    )

    confusion_matrix = {
        expected: {
            actual: 0
            for actual in sorted(SUPPORTED_INTENTS)
        }
        for expected in sorted(SUPPORTED_INTENTS)
    }

    for result in valid_results:
        expected = result["expected_intent"]
        actual = result["actual_intent"]

        if actual in SUPPORTED_INTENTS:
            confusion_matrix[expected][actual] += 1

    per_intent = {}

    for intent in sorted(SUPPORTED_INTENTS):

        true_positive = confusion_matrix[intent][intent]

        false_positive = sum(
            confusion_matrix[other][intent]
            for other in SUPPORTED_INTENTS
            if other != intent
        )

        false_negative = sum(
            confusion_matrix[intent][other]
            for other in SUPPORTED_INTENTS
            if other != intent
        )

        precision = (
            true_positive / (true_positive + false_positive)
            if true_positive + false_positive
            else 0.0
        )

        recall = (
            true_positive / (true_positive + false_negative)
            if true_positive + false_negative
            else 0.0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )

        support = sum(confusion_matrix[intent].values())

        per_intent[intent] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "support": support,
        }

    return {
        "total_cases": total,
        "correct_predictions": correct,
        "incorrect_predictions": total - correct,
        "accuracy": round(correct / total, 4),
        "per_intent": per_intent,
        "confusion_matrix": confusion_matrix,
    }


# ---------------------------------------------------------
# TOOL SELECTION METRICS
# ---------------------------------------------------------

def calculate_tool_selection_metrics(results: list[dict]) -> dict:
    """Evaluate conditional graph routing accuracy."""

    valid_results = [
        result
        for result in results
        if (
            result.get("status") == "success"
            and "tool_selection_passed" in result
        )
    ]

    total = len(valid_results)

    if total == 0:
        return {
            "total_cases": 0,
            "correct_predictions": 0,
            "incorrect_predictions": 0,
            "accuracy": 0.0,
            "route_details": {},
        }

    correct = sum(
        result["tool_selection_passed"]
        for result in valid_results
    )

    route_details = {}

    for result in valid_results:
        expected = result["expected_node"]
        actual = result["actual_node"]

        if expected not in route_details:
            route_details[expected] = {
                "total": 0,
                "correct": 0,
                "incorrect": 0,
            }

        route_details[expected]["total"] += 1

        if expected == actual:
            route_details[expected]["correct"] += 1
        else:
            route_details[expected]["incorrect"] += 1

    return {
        "total_cases": total,
        "correct_predictions": correct,
        "incorrect_predictions": total - correct,
        "accuracy": round(correct / total, 4),
        "route_details": route_details,
    }


# ---------------------------------------------------------
# SAVE RESULTS
# ---------------------------------------------------------

def save_results(output: dict) -> Path:
    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S")

    output_path = (
        RESULTS_DIR
        / f"custom_evaluation_{timestamp}.json"
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False,
        )

    return output_path


# ---------------------------------------------------------
# MAIN EVALUATION
# ---------------------------------------------------------

def run_evaluation():

    print("\n" + "=" * 60)
    print("HELIX SUPPORT AI - CUSTOM AGENT EVALUATION")
    print("=" * 60)

    cases = load_evaluation_cases()

    intent_cases = [
        case
        for case in cases
        if case.get("expected_intent")
    ]

    if not intent_cases:
        raise ValueError(
            "No cases with expected_intent found in the dataset."
        )

    print(f"Total dataset cases: {len(cases)}")
    print(f"Intent cases: {len(intent_cases)}")

    results = []

    for index, case in enumerate(intent_cases, start=1):

        case_id = case.get("id", f"case_{index}")

        print(
            f"\nEvaluating {index}/{len(intent_cases)}: {case_id}"
        )

        result = evaluate_intent(case)
        results.append(result)

        if result["status"] == "success":

            intent_status = (
                "PASS" if result["intent_passed"] else "FAIL"
            )

            routing_status = (
                "PASS"
                if result["tool_selection_passed"]
                else "FAIL"
            )

            print(
                f"  Intent: {result['expected_intent']} "
                f"-> {result['actual_intent']} "
                f"[{intent_status}]"
            )

            print(
                f"  Route:  {result['expected_node']} "
                f"-> {result['actual_node']} "
                f"[{routing_status}]"
            )

        else:
            print(f"  Error: {result['reason']}")

    # Calculate metrics separately.
    intent_metrics = calculate_intent_metrics(results)

    tool_metrics = calculate_tool_selection_metrics(results)

    # Prepare evaluation report.
    output = {
        "project": "Helix Support AI",
        "evaluation_type": "Custom Agent Evaluation",
        "evaluation_timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "metrics": {
            "intent_classification": intent_metrics,
            "tool_selection": tool_metrics,
        },

        "results": results,
    }

    output_path = save_results(output)

    # -----------------------------------------------------
    # INTENT REPORT
    # -----------------------------------------------------

    print("\n" + "=" * 60)
    print("INTENT CLASSIFICATION RESULTS")
    print("=" * 60)

    print(f"Total cases: {intent_metrics['total_cases']}")
    print(f"Correct: {intent_metrics['correct_predictions']}")
    print(f"Incorrect: {intent_metrics['incorrect_predictions']}")
    print(f"Accuracy: {intent_metrics['accuracy']:.2%}")

    print("\nPer-intent performance:")

    for intent, scores in intent_metrics["per_intent"].items():

        if scores["support"] == 0:
            continue

        print(
            f"{intent}: "
            f"Precision={scores['precision']:.2%}, "
            f"Recall={scores['recall']:.2%}, "
            f"F1={scores['f1_score']:.2%}"
        )

    # -----------------------------------------------------
    # TOOL SELECTION REPORT
    # -----------------------------------------------------

    print("\n" + "=" * 60)
    print("TOOL SELECTION RESULTS")
    print("=" * 60)

    print(f"Total cases: {tool_metrics['total_cases']}")
    print(f"Correct routes: {tool_metrics['correct_predictions']}")
    print(f"Incorrect routes: {tool_metrics['incorrect_predictions']}")
    print(f"Accuracy: {tool_metrics['accuracy']:.2%}")

    print("\nRoute performance:")

    for route, details in tool_metrics["route_details"].items():

        print(
            f"{route}: "
            f"{details['correct']}/{details['total']} correct"
        )

    print(f"\nResults saved: {output_path}")

    print("\n" + "=" * 60)
    print("CUSTOM EVALUATION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    run_evaluation()
