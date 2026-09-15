"""Pydantic schemas shared across the graph, RAG, eval, and Slack layers.

Structured outputs are enforced end to end: the LLM is always asked to fill
one of these schemas, never free text, so malformed responses fail validation
loudly instead of silently corrupting downstream state.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["low", "medium", "high", "critical"]
Category = Literal[
    "config_error",
    "database",
    "hardware_infra",
    "race_condition_failover",
    "networking",
    "security",
    "other",
]


class ClassificationResult(BaseModel):
    severity: Severity
    category: Category
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str = Field(description="Brief justification grounded in the incident text.")


class RetrievedDoc(BaseModel):
    doc_id: str
    doc_type: Literal["postmortem", "runbook"]
    title: str
    text: str
    category: Category
    score: float


class TriageResponse(BaseModel):
    summary: str
    recommended_actions: list[str]
    similar_incidents: list[str] = Field(default_factory=list, description="Titles of similar past postmortems used.")
    runbook_references: list[str] = Field(default_factory=list, description="Titles of runbooks used.")


class ClarifyingQuestion(BaseModel):
    question: str
    reason: str = Field(description="Why the classifier couldn't confidently proceed.")
