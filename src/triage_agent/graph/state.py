"""LangGraph state schema.

This is the only object that flows between nodes. Keep it a flat, serializable
Pydantic-backed TypedDict so state can later be checkpointed (e.g. to resume a
conversation after a clarifying question) without extra translation code.
"""

from __future__ import annotations

from typing import Optional, TypedDict

from triage_agent.models import ClassificationResult, RetrievedDoc, TriageResponse


class TriageState(TypedDict, total=False):
    # inputs
    incident_text: str
    channel_id: str
    thread_ts: str
    user_id: str

    # produced by classify_node
    classification: Optional[ClassificationResult]

    # produced by retrieve_node
    retrieved_docs: list[RetrievedDoc]

    # produced by draft_response_node
    response: Optional[TriageResponse]

    # produced by severity_intake_node
    clarifying_question: Optional[str]

    # routing flags, set along the way
    needs_clarification: bool
    escalated: bool
    error: Optional[str]
