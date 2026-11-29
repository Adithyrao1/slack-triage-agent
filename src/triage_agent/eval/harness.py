"""Eval harness: score the graph against the labeled eval set and track the
run in MLflow so prompt/model/retrieval changes are comparable over time
instead of one-off print statements.

    uv run python -m triage_agent.eval.harness
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import mlflow
from sklearn.metrics import accuracy_score, classification_report

from triage_agent.config import get_settings
from triage_agent.graph.build import build_graph


@dataclass
class EvalExample:
    incident_text: str
    severity: str
    category: str


def load_eval_set(path: Path) -> list[EvalExample]:
    examples = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            examples.append(EvalExample(row["incident_text"], row["severity"], row["category"]))
    return examples


def run_eval(eval_set_path: str | None = None) -> dict:
    settings = get_settings()
    path = Path(eval_set_path or settings.eval_set_path)
    examples = load_eval_set(path)
    if not examples:
        raise ValueError(f"No eval examples found at {path}")

    graph = build_graph()

    true_severity, pred_severity = [], []  # preliminary severity from `classify`, every row
    final_true, final_pred = [], []  # final severity, only rows that ran through finalize_severity
    true_category, pred_category = [], []
    clarification_count = 0
    predictions = []

    for example in examples:
        result = graph.invoke({"incident_text": example.incident_text})
        classification = result.get("classification")

        if classification is None:
            clarification_count += 1
            predictions.append({"incident_text": example.incident_text, "error": result.get("error")})
            continue

        needs_clarification = bool(result.get("needs_clarification"))
        if needs_clarification:
            clarification_count += 1
        else:
            final_true.append(example.severity)
            final_pred.append(classification.severity)

        true_severity.append(example.severity)
        pred_severity.append(classification.severity)
        true_category.append(example.category)
        pred_category.append(classification.category)
        predictions.append(
            {
                "incident_text": example.incident_text,
                "true_severity": example.severity,
                "pred_severity": classification.severity,
                "true_category": example.category,
                "pred_category": classification.category,
                "needs_clarification": needs_clarification,
                "escalated": result.get("escalated", False),
            }
        )

    severity_report = classification_report(true_severity, pred_severity, output_dict=True, zero_division=0)
    category_report = classification_report(true_category, pred_category, output_dict=True, zero_division=0)

    metrics = {
        # `classify` severity is only a preliminary estimate; runs that stop at severity_intake
        # never get a final one, so the two are reported separately.
        "severity_accuracy_preliminary": severity_report["accuracy"],
        "severity_accuracy_final": accuracy_score(final_true, final_pred) if final_true else float("nan"),
        "n_final_severity": len(final_true),
        "category_accuracy": category_report["accuracy"],
        "clarification_rate": clarification_count / len(examples),
        "n_examples": len(examples),
    }

    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    mlflow.set_experiment(settings.mlflow_experiment_name)
    with mlflow.start_run():
        mlflow.log_params(
            {
                "llm_provider": settings.llm_provider,
                "llm_model": settings.llm_model,
                "embedding_model_name": settings.embedding_model_name,
                "retrieval_top_k": settings.retrieval_top_k,
            }
        )
        mlflow.log_metrics(metrics)

        predictions_path = Path("eval_predictions.json")
        predictions_path.write_text(json.dumps(predictions, indent=2), encoding="utf-8")
        mlflow.log_artifact(str(predictions_path))
        predictions_path.unlink()

    return metrics


if __name__ == "__main__":
    print(json.dumps(run_eval(), indent=2))
