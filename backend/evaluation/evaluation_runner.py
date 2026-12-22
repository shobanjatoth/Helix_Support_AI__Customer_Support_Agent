
import json
from pathlib import Path
from datetime import datetime, timezone

from evaluation.dataset_loader import load_evaluation_cases
from app.services.rag_pipeline_service import run_policy_rag
from app.services.llm_service import generate_support_response


RESULTS_DIR = Path(__file__).resolve().parent / "results"


def run_evaluation_cases() -> list[dict]:
    """Collect actual RAG and LLM outputs for evaluation."""

    cases = load_evaluation_cases()
    results = []

    for index, case in enumerate(cases, start=1):
        print(f"\nEvaluating {index}/{len(cases)}: {case['id']}")

        result = {
            "id": case["id"],
            "category": case["category"],
            "question": case["question"],
            "expected_intent": case["expected_intent"],
            "reference": case["expected_answer"],
            "expected_source": case.get("expected_source"),
            "user_input": case["question"],
            "response": "",
            "retrieved_contexts": [],
            "status": "pending",
        }

        if case["category"] != "policy_question":
            result["status"] = "skipped_custom_evaluation"
            result["note"] = (
                "Requires a separate workflow evaluator."
            )
            results.append(result)
            continue

        try:
            # Retrieve context only once.
            rag_result = run_policy_rag(case["question"])

            # Generate an answer using the same production LLM logic.
            actual = generate_support_response(
                query=case["question"],
                context=rag_result["context"],
                sources=rag_result["sources"],
            )

            result.update({
                "response": actual["answer"],
                "retrieved_contexts": [
                    chunk.strip()
                    for chunk in rag_result["context"].split(
                        "\n\n---\n\n"
                    )
                    if chunk.strip()
                ],
                "provider": actual["provider"],
                "model": actual["model"],
                "sources": actual["sources"],
                "retrieved_chunks": rag_result["retrieved_chunks"],
                "status": "success",
            })

        except Exception as exc:
            result["status"] = "error"
            result["error"] = str(exc)

        results.append(result)

    return results


def save_results(results: list[dict]) -> Path:
    """Save evaluation results as JSON."""

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_path = RESULTS_DIR / f"evaluation_{timestamp}.json"

    def json_serializer(value):
        if hasattr(value, "item"):
            return value.item()

        raise TypeError(
            f"Object of type {type(value).__name__} "
            "is not JSON serializable"
        )

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False,
            default=json_serializer,
        )

    return output_path


if __name__ == "__main__":
    results = run_evaluation_cases()
    output_path = save_results(results)

    successful = sum(
        item["status"] == "success" for item in results
    )
    skipped = sum(
        item["status"] == "skipped_custom_evaluation"
        for item in results
    )
    failed = sum(
        item["status"] == "error" for item in results
    )

    print("\n" + "=" * 55)
    print("HELIX AI EVALUATION DATA COLLECTION")
    print("=" * 55)
    print("Total cases:", len(results))
    print("Policy cases collected:", successful)
    print("Custom cases pending:", skipped)
    print("Failed:", failed)
    print("Results saved:", output_path)
