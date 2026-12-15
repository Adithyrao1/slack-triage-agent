"""Category-classification comparison: majority class vs embeddings+LogReg vs NLI zero-shot vs the LLM classifier.

Scope is category only (severity is a separate experiment). Every method is scored on the same
held-out-from-the-KB eval set and logged as its own MLflow run so they can be compared side by side.

    uv run python -m triage_agent.eval.category_baselines
    uv run python -m triage_agent.eval.category_baselines --methods embed_lr \
        --embedding-models sentence-transformers/all-MiniLM-L6-v2 BAAI/bge-small-en-v1.5

Fairness note: the embedding classifier is *trained*, so it is scored with stratified k-fold
cross-validation (each report is predicted by a model that never saw it). The LLM, NLI and majority
baselines need no training and are scored on all rows. Both therefore predict every one of the
N rows exactly once, and the metrics are directly comparable.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

DEFAULT_EVAL_SET = "data/eval_set/eval_set.jsonl"
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
ERROR_LABEL = "error"  # a failed LLM call counts as a wrong prediction, never silently dropped


def load_eval_set(path: str | Path) -> list[dict]:
    rows = []
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    if not rows:
        raise ValueError(f"No rows in {path}")
    return rows


def compute_metrics(y_true: list[str], y_pred: list[str]) -> dict:
    """Accuracy + macro-F1 (headline), plus per-class report and confusion matrix.

    Labels = every true class plus anything extra the model predicted (e.g. 'other', 'error'),
    so off-label predictions show up in the matrix instead of vanishing.
    """
    true_labels = sorted(set(y_true))
    extra = sorted(set(y_pred) - set(true_labels))
    labels = true_labels + extra
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        # macro over the true classes only: an off-label prediction is simply a miss
        "macro_f1": f1_score(y_true, y_pred, labels=true_labels, average="macro", zero_division=0),
        "labels": labels,
        "report": classification_report(y_true, y_pred, labels=labels, output_dict=True, zero_division=0),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
    }


# --------------------------------------------------------------------------- predictors
# Each returns (predictions, extra_params, seconds_per_example).


def predict_majority(rows: list[dict]) -> tuple[list[str], dict, float, list[list[str]]]:
    majority = Counter(r["category"] for r in rows).most_common(1)[0][0]
    preds = [majority] * len(rows)
    return preds, {"majority_class": majority}, 0.0, [preds]


def predict_embed_lr(
    rows: list[dict], embedding_model: str, folds: int = 5, seeds: int = 10, C: float = 10.0
) -> tuple[list[str], dict, float, list[list[str]]]:
    """Returns (seed-0 predictions, params, embed seconds/example, predictions for every seed).

    Embeddings are computed once; only the CV split (and so the trained head) changes per seed.
    """
    from sentence_transformers import SentenceTransformer

    texts = [r["incident_text"] for r in rows]
    y = np.array([r["category"] for r in rows])

    model = SentenceTransformer(embedding_model)
    model.encode(texts[:8], normalize_embeddings=True, show_progress_bar=False)  # warm-up, untimed
    t0 = time.perf_counter()
    X = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    embed_s = (time.perf_counter() - t0) / len(texts)

    all_preds = []
    for seed in range(seeds):
        clf = LogisticRegression(C=C, max_iter=2000)
        cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
        all_preds.append([str(p) for p in cross_val_predict(clf, X, y, cv=cv)])
    params = {"embedding_model": embedding_model, "cv_folds": folds, "logreg_C": C, "n_seeds": seeds}
    return all_preds[0], params, embed_s, all_preds


# Natural-language phrasings of each category for the NLI hypothesis. Same 7-way label space the
# LLM classifier sees (including 'other', which never appears in the eval set), so the two
# zero-shot methods are compared on equal terms.
NLI_LABEL_PHRASES: dict[str, str] = {
    "config_error": "a bad configuration change or deployment",
    "database": "a database problem",
    "hardware_infra": "a hardware or infrastructure failure",
    "race_condition_failover": "a race condition or a failover gone wrong",
    "networking": "a networking problem",
    "security": "a security breach or vulnerability",
    "other": "something else",
}
DEFAULT_NLI_MODEL = "facebook/bart-large-mnli"
DEFAULT_NLI_TEMPLATE = "This incident was caused by {}."


def predict_nli(
    rows: list[dict], model_name: str = DEFAULT_NLI_MODEL, template: str = DEFAULT_NLI_TEMPLATE,
    batch_size: int = 8, include_other: bool = True,
) -> tuple[list[str], dict, float, list[list[str]]]:
    """Zero-shot classification via an NLI model: each label becomes a hypothesis
    ("This incident was caused by a database problem.") and the label whose hypothesis is most
    entailed by the report wins. No training, so it is scored on all rows like the LLM."""
    from transformers import pipeline

    phrase_to_cat = {v: k for k, v in NLI_LABEL_PHRASES.items()}
    clf = pipeline("zero-shot-classification", model=model_name, device=-1)
    texts = [r["incident_text"] for r in rows]
    # include_other=False is an ablation: the "something else" hypothesis is a catch-all that NLI
    # models entail easily, so dropping it shows how much of the gap that one label causes.
    labels = [v for k, v in NLI_LABEL_PHRASES.items() if include_other or k != "other"]
    clf(texts[:2], candidate_labels=labels, hypothesis_template=template)  # warm-up, untimed

    t0 = time.perf_counter()
    outs = clf(texts, candidate_labels=labels, hypothesis_template=template, multi_label=False,
               batch_size=batch_size)
    per_example = (time.perf_counter() - t0) / len(texts)
    preds = [phrase_to_cat[o["labels"][0]] for o in outs]
    params = {"nli_model": model_name, "hypothesis_template": template, "n_labels": len(labels),
              "include_other": include_other}
    return preds, params, per_example, [preds]


def predict_llm(rows: list[dict]) -> tuple[list[str], dict, float, list[list[str]]]:
    # Reuse the production classify node so we score the real prompt, not a lookalike.
    from triage_agent.config import get_settings
    from triage_agent.graph.nodes import classify_node

    settings = get_settings()
    preds, t0 = [], time.perf_counter()
    for r in rows:
        out = classify_node({"incident_text": r["incident_text"]})
        preds.append(out["classification"].category if "classification" in out else ERROR_LABEL)
    per_example = (time.perf_counter() - t0) / len(rows)
    return preds, {"llm_provider": settings.llm_provider, "llm_model": settings.llm_model}, per_example, [preds]


# --------------------------------------------------------------------------- tracking


def seed_stats(y_true: list[str], all_preds: list[list[str]]) -> dict:
    """Mean/std of accuracy and macro-F1 across repeated-CV seeds (std is 0 for one-shot methods)."""
    ms = [compute_metrics(y_true, p) for p in all_preds]
    acc = np.array([m["accuracy"] for m in ms])
    f1 = np.array([m["macro_f1"] for m in ms])
    return {"accuracy_mean": float(acc.mean()), "accuracy_std": float(acc.std(ddof=1)) if len(acc) > 1 else 0.0,
            "macro_f1_mean": float(f1.mean()), "macro_f1_std": float(f1.std(ddof=1)) if len(f1) > 1 else 0.0,
            "macro_f1_per_seed": [float(x) for x in f1]}


def _git_dirty() -> bool | str:
    import subprocess

    try:
        out = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                             capture_output=True, text=True, timeout=10, check=True).stdout
        return bool(out.strip())
    except Exception:
        return "unknown"


def log_run(name: str, rows: list[dict], preds: list[str], params: dict, sec_per_example: float,
            all_preds: list[list[str]], eval_set_path: str, experiment: str, tracking_uri: str) -> dict:
    import mlflow

    y_true = [r["category"] for r in rows]
    m = compute_metrics(y_true, preds)
    stats = seed_stats(y_true, all_preds)
    m["seed_stats"] = stats

    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment)
    with mlflow.start_run(run_name=name):
        mlflow.set_tag("git_dirty", str(_git_dirty()))  # MLflow logs the commit but not whether the tree was clean
        mlflow.log_params({"method": name.split(":")[0], "task": "category", "n_examples": len(rows),
                           "eval_set": eval_set_path, **params})
        mlflow.log_metrics({"accuracy": stats["accuracy_mean"], "macro_f1": stats["macro_f1_mean"],
                            "accuracy_std": stats["accuracy_std"], "macro_f1_std": stats["macro_f1_std"],
                            "sec_per_example": sec_per_example,
                            "n_errors": sum(p == ERROR_LABEL for p in preds)})
        for label, cls in m["report"].items():
            if label in m["labels"]:
                mlflow.log_metrics({f"f1__{label}": cls["f1-score"], f"recall__{label}": cls["recall"]})
        mlflow.log_dict({"labels": m["labels"], "matrix": m["confusion_matrix"]}, "confusion_matrix.json")
        mlflow.log_dict(
            [{"id": r.get("id"), "true": r["category"], "pred": p, "text": r["incident_text"]}
             for r, p in zip(rows, preds)],
            "predictions.json",
        )
    return m


def main() -> None:
    from triage_agent.config import get_settings

    settings = get_settings()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--eval-set", default=DEFAULT_EVAL_SET)
    ap.add_argument("--methods", nargs="+", default=["majority", "embed_lr", "llm"],
                    choices=["majority", "embed_lr", "nli", "llm"])
    ap.add_argument("--embedding-models", nargs="+", default=[DEFAULT_EMBEDDING_MODEL])
    ap.add_argument("--nli-model", default=DEFAULT_NLI_MODEL)
    ap.add_argument("--nli-no-other", action="store_true",
                    help="ablation: drop the 'other' label from the NLI candidates (6 real categories only)")
    ap.add_argument("--experiment", default="category-baselines")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--seeds", type=int, default=10, help="repeated-CV seeds for the embedding classifier")
    ap.add_argument("--out", default=None, help="write full results (metrics, predictions) to this JSON file")
    ap.add_argument("--limit", type=int, default=None, help="only use the first N rows (smoke tests; log to a throwaway --experiment)")
    args = ap.parse_args()

    rows = load_eval_set(args.eval_set)
    if args.limit:
        rows = rows[: args.limit]
    jobs: list[tuple[str, callable]] = []
    if "majority" in args.methods:
        jobs.append(("majority", lambda: predict_majority(rows)))
    if "embed_lr" in args.methods:
        for em in args.embedding_models:
            jobs.append((f"embed_lr:{em.split('/')[-1]}", lambda em=em: predict_embed_lr(rows, em, args.folds, args.seeds)))
    if "nli" in args.methods:
        suffix = ":no_other" if args.nli_no_other else ""
        jobs.append((f"nli:{args.nli_model.split('/')[-1]}{suffix}",
                     lambda: predict_nli(rows, args.nli_model, include_other=not args.nli_no_other)))
    if "llm" in args.methods:
        jobs.append((f"llm:{settings.llm_model}", lambda: predict_llm(rows)))

    print(f"{len(rows)} examples | task=category | eval_set={args.eval_set}\n")
    print(f"{'method':<42}{'accuracy':>16}{'macro_f1':>16}{'s/example':>11}")
    results = {}
    for name, fn in jobs:
        preds, params, spe, all_preds = fn()
        m = log_run(name, rows, preds, params, spe, all_preds, args.eval_set, args.experiment,
                    settings.mlflow_tracking_uri)
        s = m["seed_stats"]
        print(f"{name:<42}{s['accuracy_mean']:>9.3f}+/-{s['accuracy_std']:.3f}"
              f"{s['macro_f1_mean']:>9.3f}+/-{s['macro_f1_std']:.3f}{spe:>11.4f}")
        results[name] = {"params": params, "sec_per_example": spe, "seed_stats": s, "labels": m["labels"],
                         "report": m["report"], "confusion_matrix": m["confusion_matrix"],
                         "preds_seed0": preds, "preds_all_seeds": all_preds}
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps({"ids": [r.get("id") for r in rows],
                                              "y_true": [r["category"] for r in rows],
                                              "results": results}, indent=2), encoding="utf-8")
    print("\nCompare runs:  mlflow ui   (experiment: %s)" % args.experiment)


if __name__ == "__main__":
    main()
