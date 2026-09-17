"""Graph wiring: this is the one place the conditional routing is visible.

    START -> classify --(route_after_classification)--> escalate | severity_intake | finalize_severity
    severity_intake -> END                    (blast radius/duration/data loss unclear: wait)
    finalize_severity -- ... --> escalate | retrieve
                                            (blast radius/duration/data loss already all known
                                             -- from the report itself -- so no need to ask)
    escalate -> retrieve -> draft -> END
    retrieve -> draft -> END

Category is never gated behind a confidence check -- classify_node always commits to a
best-guess category, so there's no low-confidence "clarify" branch here. The only follow-up
question this graph ever asks is for missing severity signals (severity_intake), because
that's the one thing genuinely being fetched from the human rather than guessed.

There's a single graph, not one per "pass": a reply that answers a clarifying question is
folded into the original incident_text by the Slack layer (see `slack/thread_context_store.py`)
and re-run through this same graph from START, rather than resuming mid-graph. That's simpler
than checkpointing.
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from triage_agent.graph.nodes import (
    classify_node,
    draft_response_node,
    escalate_node,
    finalize_severity_node,
    retrieve_node,
    route_after_classification,
    route_after_severity,
    severity_intake_node,
)
from triage_agent.graph.state import TriageState


def build_graph():
    graph = StateGraph(TriageState)

    graph.add_node("classify", classify_node)
    graph.add_node("severity_intake", severity_intake_node)
    graph.add_node("finalize_severity", finalize_severity_node)
    graph.add_node("escalate", escalate_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("draft", draft_response_node)

    graph.add_edge(START, "classify")
    graph.add_conditional_edges(
        "classify",
        route_after_classification,
        {
            "escalate": "escalate",
            "severity_intake": "severity_intake",
            "finalize_severity": "finalize_severity",
        },
    )
    graph.add_edge("severity_intake", END)
    graph.add_conditional_edges(
        "finalize_severity",
        route_after_severity,
        {"escalate": "escalate", "retrieve": "retrieve"},
    )
    graph.add_edge("escalate", "retrieve")
    graph.add_edge("retrieve", "draft")
    graph.add_edge("draft", END)

    return graph.compile()
