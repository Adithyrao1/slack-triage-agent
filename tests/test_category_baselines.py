from triage_agent.eval.category_baselines import compute_metrics, load_eval_set, predict_majority


def test_perfect_predictions():
    y = ["a", "b", "a", "b"]
    m = compute_metrics(y, y)
    assert m["accuracy"] == 1.0
    assert m["macro_f1"] == 1.0


def test_off_label_prediction_counts_as_miss_and_appears_in_matrix():
    m = compute_metrics(["a", "b", "b"], ["a", "other", "error"])
    assert m["accuracy"] == 1 / 3
    assert "other" in m["labels"] and "error" in m["labels"]
    assert len(m["confusion_matrix"]) == len(m["labels"])


def test_majority_baseline_predicts_most_common():
    rows = [{"category": "x"}, {"category": "x"}, {"category": "y"}]
    preds, params, _, all_preds = predict_majority(rows)
    assert all_preds == [preds]
    assert preds == ["x"] * 3 and params["majority_class"] == "x"


def test_eval_set_is_well_formed():
    rows = load_eval_set("data/eval_set/eval_set.jsonl")
    assert len(rows) == 120
    assert len({r["id"] for r in rows}) == 120
    assert {r["severity"] for r in rows} == {"low", "medium", "high", "critical"}


def test_nli_labels_cover_the_category_enum_one_to_one():
    from typing import get_args

    from triage_agent.eval.category_baselines import NLI_LABEL_PHRASES
    from triage_agent.models import Category

    assert set(NLI_LABEL_PHRASES) == set(get_args(Category))
    assert len(set(NLI_LABEL_PHRASES.values())) == len(NLI_LABEL_PHRASES)  # phrases must map back uniquely
