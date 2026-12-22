
import json
from datetime import datetime, timezone
from pathlib import Path


RESULTS_DIR = Path(__file__).resolve().parent / "results"


def load_latest(prefix: str) -> tuple[dict, str]:
    """Load the newest evaluation result matching a filename prefix."""
    files = list(RESULTS_DIR.glob(f"{prefix}*.json"))

    if not files:
        raise FileNotFoundError(
            f"No result file found for prefix: {prefix}"
        )

    latest_file = max(files, key=lambda path: path.stat().st_mtime)

    with latest_file.open("r", encoding="utf-8") as file:
        return json.load(file), latest_file.name


def build_report() -> dict:
    # Load the latest result from each evaluation suite.
    custom, custom_file = load_latest("custom_evaluation_")
    order, order_file = load_latest("order_evaluation_")
    escalation, escalation_file = load_latest("escalation_evaluation_")
    ragas, ragas_file = load_latest("ragas_evaluation_")

    # -------------------------------
    # 1. Intent classification
    # -------------------------------
    intent = custom["metrics"]["intent_classification"]

    intent_report = {
        "total_cases": intent["total_cases"],
        "passed": intent["correct_predictions"],
        "failed": intent["incorrect_predictions"],
        "accuracy": intent["accuracy"],
        "per_intent": intent.get("per_intent", {}),
        "confusion_matrix": intent.get("confusion_matrix", {}),
    }

    # -------------------------------
    # 2. Graph conditional routing
    # -------------------------------
    routing = custom["metrics"]["tool_selection"]

    routing_report = {
        "total_cases": routing["total_cases"],
        "passed": routing["correct_predictions"],
        "failed": routing["incorrect_predictions"],
        "accuracy": routing["accuracy"],
        "route_details": routing.get("route_details", {}),
    }

    # -------------------------------
    # 3. RAGAS evaluation
    # -------------------------------
    ragas_summary = ragas["summary"]

    ragas_report = {
        "total_cases": ragas_summary["total_cases"],
        "successful_cases": ragas_summary["successful_cases"],
        "failed_cases": ragas_summary["failed_cases"],
        "overall_average_score": ragas_summary[
            "overall_average_score"
        ],
        "metric_summary": ragas_summary["metric_summary"],
        "note": (
            "RAGAS successful_cases measures evaluation execution, "
            "not whether the quality score passed a threshold."
        ),
    }

    # -------------------------------
    # 4. Order lookup evaluation
    # -------------------------------
    order_metrics = order["metrics"]

    order_report = {
        "total_tests": order_metrics["total_tests"],
        "passed": order_metrics["passed"],
        "failed": order_metrics["failed"],
        "accuracy": order_metrics["accuracy"],
        "security_checks_passed": order_metrics[
            "security_checks_passed"
        ],
        "security_checks_failed": order_metrics[
            "security_checks_failed"
        ],
    }

    # -------------------------------
    # 5. Escalation evaluation
    # -------------------------------
    escalation_report = {
        "overall": escalation["overall_metrics"],
        "category_detection": escalation["category_metrics"],
        "missing_information_handling": escalation[
            "information_metrics"
        ],
        "ticket_workflow": escalation["escalation_metrics"],
    }

    # -------------------------------
    # 6. Overall summary
    # -------------------------------
    # Count each evaluation case once.
    # Custom evaluation contains both intent and routing metrics
    # for the same six test cases.
    total_cases = (
        intent["total_cases"]
        + order_metrics["total_tests"]
        + escalation["overall_metrics"]["total"]
        + ragas_summary["total_cases"]
    )

    completed_cases = (
        intent["total_cases"]
        + order_metrics["total_tests"]
        + escalation["overall_metrics"]["total"]
        + ragas_summary["successful_cases"]
    )

    # This is an execution summary, not a combined quality score.
    summary = {
        "total_evaluation_cases": total_cases,
        "evaluation_cases_completed": completed_cases,
        "evaluation_execution_failures": (
            total_cases - completed_cases
        ),
        "evaluation_suites": 5,
        "overall_execution_status": "completed",
        "composite_quality_score": None,
        "note": (
            "No single composite quality score is calculated because "
            "the evaluation suites measure different capabilities."
        ),
    }

    return {
        "project": "Helix Support AI",
        "evaluation_type": "Consolidated AI Evaluation",
        "generated_at": datetime.now(timezone.utc).isoformat(),

        "source_files": {
            "custom_agent": custom_file,
            "order_lookup": order_file,
            "escalation": escalation_file,
            "ragas": ragas_file,
        },

        "summary": summary,

        "evaluations": {
            "intent_classification": intent_report,
            "graph_conditional_routing": routing_report,
            "ragas": ragas_report,
            "order_lookup": order_report,
            "escalation": escalation_report,
        },
    }


def main():
    print("=" * 65)
    print("HELIX SUPPORT AI - CONSOLIDATED EVALUATION")
    print("=" * 65)

    try:
        report = build_report()

        timestamp = datetime.now(timezone.utc).strftime(
            "%Y%m%d_%H%M%S"
        )

        output_file = (
            RESULTS_DIR
            / f"consolidated_evaluation_{timestamp}.json"
        )

        with output_file.open("w", encoding="utf-8") as file:
            json.dump(report, file, indent=4, ensure_ascii=False)

        print("\nEVALUATION SUMMARY")
        print("-" * 65)

        summary = report["summary"]

        print(
            f"Total evaluation cases: "
            f"{summary['total_evaluation_cases']}"
        )
        print(
            f"Completed cases: "
            f"{summary['evaluation_cases_completed']}"
        )
        print(
            f"Execution failures: "
            f"{summary['evaluation_execution_failures']}"
        )

        print("\nINDIVIDUAL EVALUATION RESULTS")
        print("-" * 65)

        evaluations = report["evaluations"]

        print(
            "Intent classification: "
            f"{evaluations['intent_classification']['accuracy']:.2%}"
        )

        print(
            "Graph routing: "
            f"{evaluations['graph_conditional_routing']['accuracy']:.2%}"
        )

        print(
            "RAGAS average score: "
            f"{evaluations['ragas']['overall_average_score']:.2%}"
        )

        print(
            "Order lookup: "
            f"{evaluations['order_lookup']['accuracy']:.2%}"
        )

        print(
            "Escalation: "
            f"{evaluations['escalation']['overall']['accuracy']:.2%}"
        )

        print("\nRAGAS METRICS")
        print("-" * 65)

        for metric, details in evaluations["ragas"][
            "metric_summary"
        ].items():
            print(
                f"{metric}: "
                f"{details['average_score']:.2%}"
            )

        print("\nSOURCE FILES")
        print("-" * 65)

        for name, filename in report["source_files"].items():
            print(f"{name}: {filename}")

        print("\n" + "=" * 65)
        print("CONSOLIDATED EVALUATION COMPLETED")
        print(f"Report saved: {output_file}")
        print("=" * 65)

    except (FileNotFoundError, KeyError, json.JSONDecodeError) as error:
        print(f"\nEvaluation report generation failed: {error}")
        raise


if __name__ == "__main__":
    main()
