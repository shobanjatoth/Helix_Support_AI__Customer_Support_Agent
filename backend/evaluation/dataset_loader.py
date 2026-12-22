
import json
from pathlib import Path

from ragas import EvaluationDataset, SingleTurnSample


DATASET_PATH = (
    Path(__file__).resolve().parent
    / "datasets"
    / "helix_support_eval.json"
)


def load_evaluation_cases() -> list[dict]:
    """Load evaluation cases from the JSON dataset."""

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Evaluation dataset not found: {DATASET_PATH}"
        )

    with DATASET_PATH.open("r", encoding="utf-8") as file:
        cases = json.load(file)

    if not isinstance(cases, list):
        raise ValueError("Evaluation dataset must contain a JSON list.")

    return cases


def create_ragas_dataset() -> EvaluationDataset:
    """Convert evaluation cases into a RAGAS dataset."""

    cases = load_evaluation_cases()
    samples = []

    for case in cases:
        sample = SingleTurnSample(
            user_input=case["question"],
            reference=case["expected_answer"],
        )
        samples.append(sample)

    return EvaluationDataset(samples=samples)


if __name__ == "__main__":
    cases = load_evaluation_cases()
    dataset = create_ragas_dataset()

    print("Evaluation cases:", len(cases))
    print("RAGAS samples:", len(dataset.samples))
    print("First question:", dataset.samples[0].user_input)
