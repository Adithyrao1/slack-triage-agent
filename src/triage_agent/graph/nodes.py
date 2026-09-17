"""Node implementations for the triage graph.

Each node is a plain function: (TriageState) -> partial state update. LangGraph
merges the returned dict into the running state, so nodes only need to return
the keys they actually change.
"""

from __future__ import annotations

from triage_agent.config import get_settings
from triage_agent.graph.state import TriageState
from triage_agent.llm.client import StructuredGenerationError, get_llm_client
from triage_agent.models import ClassificationResult, SeverityAssessment, SeveritySignals, TriageResponse
from triage_agent.rag.embeddings import get_embedder
from triage_agent.rag.vectorstore import get_vector_store

SEVERITY_RUBRIC = """Severity rubric -- apply these definitions exactly, don't eyeball it from
tone or word choice:
- critical: permanent/unrecoverable data loss, OR a full outage lasting roughly 5+ hours, OR
  impact/exposure at societal scale (>$100M, or >50M records), OR a destroyed datacenter.
- high: a clearly customer-visible full or near-full outage, or a major security exposure, but
  bounded -- either short (<2h) with broad/global reach, or longer but partial (single
  zone/feature), with no permanent data loss.
- medium: degraded or partial functionality, contained blast radius, under ~2h, no data loss,
  no multi-service cascade.
- low: minor, narrow in scope, brief, or contained before it reached broad user impact.
When the evidence doesn't clearly support the higher severity, default to the lower one."""

CLASSIFY_SYSTEM_PROMPT = f"""You are an incident triage classifier for an SRE/on-call team.
Given a raw incident report (often terse, posted in Slack), determine its root-cause category
and give a preliminary severity estimate -- pick your best category even from a terse report,
there is no "I'm not sure" option here.

Also extract the 3 severity signals (blast_radius, estimated_duration, data_loss) directly from
the report. Only fill one in when the report clearly states or strongly implies it -- otherwise
leave it "unknown" (or null for duration) rather than guessing. An on-call engineer will always
be asked to fill in whatever you couldn't confidently infer, so under-filling here is the safe
choice, not a failure -- that follow-up step is what actually pins down severity, not this
preliminary guess.

{SEVERITY_RUBRIC}

Treat the severity field here as only a preliminary estimate -- the final severity is decided
once blast radius, duration, and data loss are all known (whether inferred here or answered by
an on-call engineer)."""

FINALIZE_SEVERITY_SYSTEM_PROMPT = f"""You are an incident triage classifier for an SRE/on-call
team. The root-cause category has already been determined, and blast radius, duration, and data
loss have all already been confidently established (either from the original report, or from
on-call follow-up answers folded into it). Use ONLY the rubric and those signals to decide the
final severity -- do not revert to a gut-feel read of how serious the report "sounds", and
don't ask any further questions.

{SEVERITY_RUBRIC}"""

DRAFT_SYSTEM_PROMPT = """You are an incident triage assistant. Using the classification and the
retrieved similar past incidents / runbooks below, write a concise triage response: a one or two
sentence summary, a short ordered list of recommended next actions grounded in the retrieved
runbook steps, and which similar incidents/runbooks you drew from. Do not invent steps that
aren't supported by the retrieved context."""


def classify_node(state: TriageState) -> dict:
    llm = get_llm_client()
    try:
        result = llm.generate_structured(
            ClassificationResult,
            system_prompt=CLASSIFY_SYSTEM_PROMPT,
            user_prompt=f"Incident report:\n{state['incident_text']}",
        )
    except StructuredGenerationError as exc:
        return {"error": str(exc)}
    return {"classification": result}


def _missing_severity_signals(signals: SeveritySignals) -> list[str]:
    missing = []
    if signals.blast_radius == "unknown":
        missing.append("blast_radius")
    if not signals.estimated_duration:
        missing.append("estimated_duration")
    if signals.data_loss == "unknown":
        missing.append("data_loss")
    return missing


def route_after_classification(state: TriageState) -> str:
    if state.get("error"):
        return "escalate"  # fail safe: an unclassifiable incident goes to a human, not silence

    # Category is never gated behind a confidence check: classify_node always commits to a
    # best-guess category. Severity is what actually needs more information, and that's
    # handled explicitly via severity_signals below -- not via a second, separate notion of
    # "confidence" that would just re-introduce the same guessing problem one step later.
    classification = state["classification"]
    if _missing_severity_signals(classification.severity_signals):
        return "severity_intake"
    return "finalize_severity"


def _build_severity_questions(missing: list[str]) -> str:
    prompts = {
        "blast_radius": (
            "*Blast radius* -- how widespread is the impact?\n"
            "   a) Single zone / single feature -- only part of the service or some users affected\n"
            "   b) Global / all-users -- the whole service or all users affected\n"
            "   c) Not sure"
        ),
        "estimated_duration": (
            '*Estimated duration* -- how long has this been (or was this) going on? '
            '(e.g. "10 minutes", "3 hours", "still ongoing")'
        ),
        "data_loss": "*Estimated data loss* -- yes / no / maybe",
    }
    numbered = [f"{i + 1}. {prompts[key]}" for i, key in enumerate(missing)]
    return "To pin down severity accurately, could you answer:\n\n" + "\n".join(numbered) + (
        "\n\nReply with your best answers and I'll finish the triage."
    )


def _format_known_signals(signals: SeveritySignals) -> str:
    known = []
    if signals.blast_radius != "unknown":
        known.append(f"blast radius = {signals.blast_radius}")
    if signals.estimated_duration:
        known.append(f"estimated duration = {signals.estimated_duration}")
    if signals.data_loss != "unknown":
        known.append(f"data loss = {signals.data_loss}")
    return "; ".join(known) if known else "(none -- all three came from the on-call engineer's answers below)"


def severity_intake_node(state: TriageState) -> dict:
    missing = _missing_severity_signals(state["classification"].severity_signals)
    return {
        "needs_clarification": True,
        "clarifying_question": _build_severity_questions(missing),
    }


def finalize_severity_node(state: TriageState) -> dict:
    llm = get_llm_client()
    prior = state["classification"]
    try:
        assessment = llm.generate_structured(
            SeverityAssessment,
            system_prompt=FINALIZE_SEVERITY_SYSTEM_PROMPT,
            user_prompt=(
                f"Incident report:\n{state['incident_text']}\n\n"
                f"Category (already determined): {prior.category}\n\n"
                f"Severity signals already established: {_format_known_signals(prior.severity_signals)}"
            ),
        )
    except StructuredGenerationError as exc:
        return {"error": str(exc)}
    classification = ClassificationResult(
        severity=assessment.severity,
        category=prior.category,
        reasoning=assessment.reasoning,
        severity_signals=prior.severity_signals,
    )
    return {"classification": classification}


def route_after_severity(state: TriageState) -> str:
    if state.get("error"):
        return "escalate"  # fail safe: same as route_after_classification

    settings = get_settings()
    if state["classification"].severity in settings.high_severity_levels:
        return "escalate"
    return "retrieve"


def escalate_node(state: TriageState) -> dict:
    return {"escalated": True}


def retrieve_node(state: TriageState) -> dict:
    embedder = get_embedder()
    store = get_vector_store()
    settings = get_settings()

    query_vector = embedder.embed_query(state["incident_text"])
    category = state["classification"].category if state.get("classification") else None

    postmortems = store.similarity_search(
        query_vector, k=settings.retrieval_top_k, doc_type="postmortem", category=category
    )
    runbooks = store.similarity_search(
        query_vector, k=settings.retrieval_top_k, doc_type="runbook", category=category
    )
    return {"retrieved_docs": postmortems + runbooks}


def draft_response_node(state: TriageState) -> dict:
    llm = get_llm_client()
    docs = state.get("retrieved_docs", [])
    context_block = "\n\n".join(f"[{d.doc_type}] {d.title}\n{d.text}" for d in docs) or "(no relevant documents found)"

    response = llm.generate_structured(
        TriageResponse,
        system_prompt=DRAFT_SYSTEM_PROMPT,
        user_prompt=(
            f"Incident report:\n{state['incident_text']}\n\n"
            f"Classification: {state['classification'].model_dump_json()}\n\n"
            f"Retrieved context:\n{context_block}"
        ),
    )
    return {"response": response}
