from triage_agent.graph.build import build_graph
from triage_agent.graph.nodes import route_after_classification
from triage_agent.models import ClassificationResult


def make_classification(**overrides) -> ClassificationResult:
    defaults = dict(severity="low", category="other", confidence=0.9, reasoning="test")
    defaults.update(overrides)
    return ClassificationResult(**defaults)


def test_low_confidence_routes_to_clarify():
    state = {"classification": make_classification(confidence=0.2)}
    assert route_after_classification(state) == "clarify"


def test_high_severity_routes_to_escalate():
    state = {"classification": make_classification(severity="critical", confidence=0.95)}
    assert route_after_classification(state) == "escalate"


def test_confident_low_severity_routes_to_retrieve():
    state = {"classification": make_classification(severity="low", confidence=0.95)}
    assert route_after_classification(state) == "retrieve"


def test_classification_error_routes_to_escalate_fail_safe():
    state = {"error": "LLM call failed"}
    assert route_after_classification(state) == "escalate"


def test_graph_compiles():
    graph = build_graph()
    node_names = set(graph.get_graph().nodes.keys())
    assert {"classify", "clarify", "escalate", "retrieve", "draft"} <= node_names
