
import asyncio
import json
import logging
import statistics

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import instructor
from openai import OpenAI
from google import genai
from pydantic import BaseModel

from ragas.llms import InstructorLLM
from ragas.embeddings import GoogleEmbeddings
from ragas.metrics.collections import (
    Faithfulness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    AnswerCorrectness,
)

from app.core.config import settings


# ---------------------------------------------------------
# PATHS AND CONFIGURATION
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"

INPUT_PATTERN = "evaluation_*.json"
EMBEDDING_MODEL = "gemini-embedding-001"

logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# RAGAS JUDGE MODEL ARGUMENTS
# ---------------------------------------------------------

class JudgeModelArgs(BaseModel):
    """
    Pydantic model required by RAGAS InstructorLLM.

    Do not replace this with a dictionary.
    """

    max_completion_tokens: int = 8192
    reasoning_effort: str = "low"


# ---------------------------------------------------------
# LOAD DATA COLLECTION RESULTS
# ---------------------------------------------------------

def load_latest_results() -> tuple[list[dict], Path]:
    input_files = [
        path
        for path in RESULTS_DIR.glob(INPUT_PATTERN)
        if not path.name.startswith("ragas_evaluation_")
    ]

    if not input_files:
        raise FileNotFoundError(
            f"No evaluation data files found in {RESULTS_DIR}"
        )

    input_path = max(
        input_files,
        key=lambda path: path.stat().st_mtime,
    )

    with input_path.open("r", encoding="utf-8") as file:
        results = json.load(file)

    if not isinstance(results, list):
        raise ValueError(
            "Evaluation input must contain a JSON list."
        )

    return results, input_path


# ---------------------------------------------------------
# PREPARE POLICY TEST CASES
# ---------------------------------------------------------

def prepare_policy_cases(results: list[dict]) -> list[dict]:
    policy_cases = []

    for item in results:
        if item.get("status") != "success":
            continue

        user_input = (
            item.get("user_input")
            or item.get("question")
            or ""
        )

        response = (
            item.get("response")
            or item.get("answer")
            or ""
        )

        reference = (
            item.get("reference")
            or item.get("expected_answer")
            or ""
        )

        retrieved_contexts = item.get("retrieved_contexts")

        if isinstance(retrieved_contexts, str):
            retrieved_contexts = [
                retrieved_contexts.strip()
            ] if retrieved_contexts.strip() else []

        if not retrieved_contexts:
            context = item.get("context", "")

            if isinstance(context, str) and context.strip():
                retrieved_contexts = [
                    chunk.strip()
                    for chunk in context.split("\n\n---\n\n")
                    if chunk.strip()
                ]
            else:
                retrieved_contexts = []

        if (
            not isinstance(user_input, str)
            or not user_input.strip()
            or not isinstance(response, str)
            or not response.strip()
            or not isinstance(reference, str)
            or not reference.strip()
            or not retrieved_contexts
        ):
            continue

        # Keep only non-empty text contexts.
        retrieved_contexts = [
            str(context).strip()
            for context in retrieved_contexts
            if context and str(context).strip()
        ]

        if not retrieved_contexts:
            continue

        policy_cases.append({
            "test_case_id": (
                item.get("test_case_id")
                or item.get("case_id")
                or item.get("id")
                or f"policy_case_{len(policy_cases) + 1}"
            ),
            "user_input": user_input.strip(),
            "response": response.strip(),
            "reference": reference.strip(),
            "retrieved_contexts": retrieved_contexts,
            "provider": item.get("provider"),
            "model": item.get("model"),
            "retrieved_chunks": item.get("retrieved_chunks"),
        })

    return policy_cases


# ---------------------------------------------------------
# INITIALIZE RAGAS METRICS
# ---------------------------------------------------------

def initialize_metrics() -> dict:
    if not settings.GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY is missing from configuration."
        )

    if not settings.GEMINI_API_KEY:
        raise ValueError(
            "GEMINI_API_KEY is missing from configuration."
        )

    # Groq OpenAI-compatible client.
    groq_client = OpenAI(
        api_key=settings.GROQ_API_KEY,
        base_url="https://api.groq.com/openai/v1",
    )

    # Instructor structured output.
    # JSON_SCHEMA is used instead of ordinary JSON mode.
    instructor_client = instructor.from_openai(
        groq_client,
        mode=instructor.Mode.JSON_SCHEMA,
    )

    # Groq acts as the RAGAS evaluation judge.
    # model_args must be a Pydantic model, not a dictionary.
    judge_llm = InstructorLLM(
        client=instructor_client,
        model=settings.GROQ_MODEL,
        provider="openai",
        model_args=JudgeModelArgs(),
    )

    # Gemini embedding client.
    google_client = genai.Client(
        api_key=settings.GEMINI_API_KEY
    )

    embeddings = GoogleEmbeddings(
        client=google_client,
        model=EMBEDDING_MODEL,
    )

    # Initialize evaluation metrics.
    metrics = {
        "faithfulness": Faithfulness(
            llm=judge_llm,
        ),

        "answer_relevancy": AnswerRelevancy(
            llm=judge_llm,
            embeddings=embeddings,
        ),

        "context_precision": ContextPrecision(
            llm=judge_llm,
        ),

        "context_recall": ContextRecall(
            llm=judge_llm,
        ),

        "answer_correctness": AnswerCorrectness(
            llm=judge_llm,
            embeddings=embeddings,
        ),
    }

    return metrics


# ---------------------------------------------------------
# SCORE NORMALIZATION
# ---------------------------------------------------------

def normalize_score(value: Any) -> float | None:
    if value is None:
        return None

    if hasattr(value, "item"):
        value = value.item()

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------
# EVALUATE ONE METRIC
# ---------------------------------------------------------

async def evaluate_metric(
    metric_name: str,
    metric: Any,
    case: dict,
) -> dict:

    try:
        if metric_name == "faithfulness":
            result = await metric.ascore(
                user_input=case["user_input"],
                response=case["response"],
                retrieved_contexts=case["retrieved_contexts"],
            )

        elif metric_name == "answer_relevancy":
            result = await metric.ascore(
                user_input=case["user_input"],
                response=case["response"],
            )

        elif metric_name == "context_precision":
            result = await metric.ascore(
                user_input=case["user_input"],
                reference=case["reference"],
                retrieved_contexts=case["retrieved_contexts"],
            )

        elif metric_name == "context_recall":
            result = await metric.ascore(
                user_input=case["user_input"],
                retrieved_contexts=case["retrieved_contexts"],
                reference=case["reference"],
            )

        elif metric_name == "answer_correctness":
            result = await metric.ascore(
                user_input=case["user_input"],
                response=case["response"],
                reference=case["reference"],
            )

        else:
            raise ValueError(
                f"Unsupported metric: {metric_name}"
            )

        return {
            "score": normalize_score(result.value),
            "reason": getattr(result, "reason", None),
            "status": "success",
        }

    except Exception as exc:
        logger.exception(
            "Metric evaluation failed: %s",
            metric_name,
        )

        return {
            "score": None,
            "reason": str(exc),
            "status": "error",
        }


# ---------------------------------------------------------
# EVALUATE ONE TEST CASE
# ---------------------------------------------------------

async def evaluate_case(
    case: dict,
    metrics: dict,
) -> dict:

    print(
        f"\nEvaluating: {case['test_case_id']}"
    )

    metric_results = {}

    for metric_name, metric in metrics.items():
        print(f"  Running {metric_name}...")

        metric_result = await evaluate_metric(
            metric_name=metric_name,
            metric=metric,
            case=case,
        )

        metric_results[metric_name] = metric_result

        score = metric_result["score"]

        if score is not None:
            print(f"    Score: {score:.4f}")
        else:
            print(
                f"    Failed: {metric_result['reason']}"
            )

    successful_scores = [
        result["score"]
        for result in metric_results.values()
        if result["score"] is not None
    ]

    average_score = (
        statistics.mean(successful_scores)
        if successful_scores
        else None
    )

    return {
        "test_case_id": case["test_case_id"],
        "user_input": case["user_input"],
        "response": case["response"],
        "reference": case["reference"],
        "retrieved_contexts": case["retrieved_contexts"],
        "retrieved_chunks": case["retrieved_chunks"],
        "provider": case["provider"],
        "model": case["model"],
        "metrics": metric_results,
        "average_score": average_score,
        "status": (
            "success"
            if successful_scores
            else "failed"
        ),
    }


# ---------------------------------------------------------
# AGGREGATE METRIC SCORES
# ---------------------------------------------------------

def calculate_summary(results: list[dict]) -> dict:
    metric_names = [
        "faithfulness",
        "answer_relevancy",
        "context_precision",
        "context_recall",
        "answer_correctness",
    ]

    metric_summary = {}

    for metric_name in metric_names:
        scores = [
            case["metrics"][metric_name]["score"]
            for case in results
            if case["metrics"][metric_name]["score"] is not None
        ]

        metric_summary[metric_name] = {
            "average_score": (
                round(statistics.mean(scores), 4)
                if scores
                else None
            ),
            "successful_cases": len(scores),
            "failed_cases": len(results) - len(scores),
        }

    case_averages = [
        case["average_score"]
        for case in results
        if case["average_score"] is not None
    ]

    return {
        "total_cases": len(results),
        "successful_cases": sum(
            case["status"] == "success"
            for case in results
        ),
        "failed_cases": sum(
            case["status"] == "failed"
            for case in results
        ),
        "overall_average_score": (
            round(statistics.mean(case_averages), 4)
            if case_averages
            else None
        ),
        "metric_summary": metric_summary,
    }


# ---------------------------------------------------------
# SAVE EVALUATION RESULTS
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
        / f"ragas_evaluation_{timestamp}.json"
    )

    def json_serializer(value: Any):
        if hasattr(value, "item"):
            return value.item()

        if isinstance(value, Path):
            return str(value)

        raise TypeError(
            f"Object of type {type(value).__name__} "
            "is not JSON serializable."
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
            default=json_serializer,
        )

    return output_path


# ---------------------------------------------------------
# MAIN EVALUATION RUNNER
# ---------------------------------------------------------

async def run_evaluation():
    print("\n" + "=" * 60)
    print("HELIX SUPPORT AI - RAGAS EVALUATION")
    print("=" * 60)

    # Load collected evaluation data.
    collected_results, input_path = load_latest_results()

    policy_cases = prepare_policy_cases(
        collected_results
    )

    print(f"Input file: {input_path.name}")
    print(f"Policy cases to evaluate: {len(policy_cases)}")

    if not policy_cases:
        raise ValueError(
            "No valid policy cases found. "
            "Check the evaluation data collection output."
        )

    # Initialize evaluation models.
    metrics = initialize_metrics()

    print("\nEvaluation metrics:")
    for metric_name in metrics:
        print(f"  - {metric_name}")

    # Run evaluation sequentially.
    evaluated_cases = []

    for case in policy_cases:
        result = await evaluate_case(
            case=case,
            metrics=metrics,
        )

        evaluated_cases.append(result)

    # Aggregate scores.
    summary = calculate_summary(
        evaluated_cases
    )

    output = {
        "project": "Helix Support AI",
        "evaluation_type": "RAGAS",
        "evaluation_timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "input_file": input_path.name,
        "judge_provider": "Groq",
        "judge_model": settings.GROQ_MODEL,
        "embedding_provider": "Google Gemini",
        "embedding_model": EMBEDDING_MODEL,
        "summary": summary,
        "results": evaluated_cases,
    }

    output_path = save_results(output)

    # Display summary.
    print("\n" + "=" * 60)
    print("HELIX AI EVALUATION SUMMARY")
    print("=" * 60)

    print(f"Total cases: {summary['total_cases']}")
    print(f"Successful: {summary['successful_cases']}")
    print(f"Failed: {summary['failed_cases']}")

    print("\nAverage metric scores:")

    for metric_name, details in summary["metric_summary"].items():
        score = details["average_score"]

        if score is not None:
            print(f"  {metric_name}: {score:.4f}")
        else:
            print(f"  {metric_name}: N/A")

    overall = summary["overall_average_score"]

    print(
        "\nOverall average:",
        f"{overall:.4f}" if overall is not None else "N/A",
    )

    print(f"\nResults saved: {output_path}")

    print("\n" + "=" * 60)
    print("EVALUATION COMPLETED")
    print("=" * 60)


# ---------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.ERROR,
        format="%(levelname)s: %(message)s",
    )

    asyncio.run(run_evaluation())
