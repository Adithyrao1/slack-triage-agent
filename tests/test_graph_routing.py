from triage_agent.graph.build import build_graph
from triage_agent.graph.nodes import route_after_classification, route_after_severity
from triage_agent.models import ClassificationResult, SeveritySignals


def make_signals(**overrides) -> SeveritySignals:
    defaults = dict(blast_radius="single_zone_or_feature", estimated_duration="10 minutes", data_loss="no")
    defaults.update(overrides)
    return SeveritySignals(**defaults)


def make_classification(**overrides) -> ClassificationResult:
    defaults = dict(severity="low", category="other", reasoning="test", severity_signals=make_signals())
    defaults.update(overrides)
    return ClassificationResult(**defaults)


def test_missing_severity_signal_routes_to_severity_intake():
    state = {"classification": make_classification(severity_signals=make_signals(blast_radius="unknown"))}
    assert route_after_classification(state) == "severity_intake"


def test_all_severity_signals_known_routes_directly_to_finalize_severity():
    # Blast radius / duration / data loss were all inferable from the report itself, so no
    # need to interrupt the on-call engineer with questions they already answered.
    state = {"classification": make_classification()}
    assert route_after_classification(state) == "finalize_severity"


def test_classification_error_routes_to_escalate_fail_safe():
    state = {"error": "LLM call failed"}
    assert route_after_classification(state) == "escalate"


def test_high_severity_routes_to_escalate_after_severity_finalized():
    state = {"classification": make_classification(severity="critical")}
    assert route_after_severity(state) == "escalate"


def test_low_severity_routes_to_retrieve_after_severity_finalized():
    state = {"classification": make_classification(severity="low")}
    assert route_after_severity(state) == "retrieve"


def test_severity_finalize_error_routes_to_escalate_fail_safe():
    state = {"error": "LLM call failed"}
    assert route_after_severity(state) == "escalate"


def test_graph_compiles():
    graph = build_graph()
    node_names = set(graph.get_graph().nodes.keys())
    assert {
        "classify",
        "severity_intake",
        "finalize_severity",
        "escalate",
        "retrieve",
        "draft",
    } <= node_names
