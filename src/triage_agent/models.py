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


BlastRadius = Literal["single_zone_or_feature", "global_all_users", "unknown"]
DataLoss = Literal["yes", "no", "maybe", "unknown"]


class SeveritySignals(BaseModel):
    """The 3 inputs the severity rubric actually needs, extracted from the raw report where
    possible. Anything not clearly stated/implied should come back as "unknown" (or null for
    duration) rather than a guess, so the graph knows to ask the on-call engineer for it."""

    blast_radius: BlastRadius = Field(
        description="'unknown' unless the report clearly states or strongly implies this."
    )
    estimated_duration: str | None = Field(
        default=None,
        description=(
            "e.g. '10 minutes', '3 hours', 'still ongoing' -- null unless clearly stated or "
            "strongly implied."
        ),
    )
    data_loss: DataLoss = Field(
        description="'unknown' unless the report clearly states or strongly implies this."
    )


class ClassificationResult(BaseModel):
    severity: Severity
    category: Category
    reasoning: str = Field(description="Brief justification grounded in the incident text.")
    severity_signals: SeveritySignals


class SeverityAssessment(BaseModel):
    severity: Severity
    reasoning: str = Field(description="Brief justification grounded in the rubric and the answers provided.")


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
