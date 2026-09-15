"""Graph wiring: this is the one place the conditional routing is visible.

    START -> classify --(route_after_classification)--> clarify | escalate | retrieve
    clarify -> END                          (wait for the human to answer)
    escalate -> retrieve -> draft -> END     (still produce a full triage response)
    retrieve -> draft -> END
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from triage_agent.graph.nodes import (
    classify_node,
    clarify_node,
    draft_response_node,
    escalate_node,
    retrieve_node,
    route_after_classification,
)
from triage_agent.graph.state import TriageState


def build_graph():
    graph = StateGraph(TriageState)

    graph.add_node("classify", classify_node)
    graph.add_node("clarify", clarify_node)
    graph.add_node("escalate", escalate_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("draft", draft_response_node)

    graph.add_edge(START, "classify")
    graph.add_conditional_edges(
        "classify",
        route_after_classification,
        {"clarify": "clarify", "escalate": "escalate", "retrieve": "retrieve"},
    )
    graph.add_edge("clarify", END)
    graph.add_edge("escalate", "retrieve")
    graph.add_edge("retrieve", "draft")
    graph.add_edge("draft", END)

    return graph.compile()
