"""Node implementations for the triage graph.

Each node is a plain function: (TriageState) -> partial state update. LangGraph
merges the returned dict into the running state, so nodes only need to return
the keys they actually change.
"""

from __future__ import annotations

from triage_agent.config import get_settings
from triage_agent.graph.state import TriageState
from triage_agent.llm.client import StructuredGenerationError, get_llm_client
from triage_agent.models import ClarifyingQuestion, ClassificationResult, TriageResponse
from triage_agent.rag.embeddings import get_embedder
from triage_agent.rag.vectorstore import get_vector_store

CLASSIFY_SYSTEM_PROMPT = """You are an incident triage classifier for an SRE/on-call team.
Given a raw incident report (often terse, posted in Slack), determine its severity, root-cause
category, and how confident you are. Be conservative with confidence: if the report is vague,
ambiguous, or missing key details (affected service, blast radius, error signal), lower your
confidence rather than guessing. Reserve "critical"/"high" severity for reports that clearly
describe customer-facing impact, data loss risk, or a full outage."""

CLARIFY_SYSTEM_PROMPT = """You are an incident triage assistant. Your classification of the
incident below was low-confidence. Write one concise, specific clarifying question that would
let you confidently determine its severity and category (e.g. asking for affected service,
scope of impact, or error signal). Do not guess an answer yourself."""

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


def route_after_classification(state: TriageState) -> str:
    if state.get("error"):
        return "escalate"  # fail safe: an unclassifiable incident goes to a human, not silence

    settings = get_settings()
    classification = state["classification"]
    if classification.confidence < settings.confidence_threshold:
        return "clarify"
    if classification.severity in settings.high_severity_levels:
        return "escalate"
    return "retrieve"


def clarify_node(state: TriageState) -> dict:
    classification = state.get("classification")
    if classification is None:
        question = ClarifyingQuestion(
            question="Could you share which service is affected and what error/symptom you're seeing?",
            reason="Classification failed entirely.",
        )
    else:
        llm = get_llm_client()
        question = llm.generate_structured(
            ClarifyingQuestion,
            system_prompt=CLARIFY_SYSTEM_PROMPT,
            user_prompt=(
                f"Incident report:\n{state['incident_text']}\n\n"
                f"Low-confidence classification: {classification.model_dump_json()}"
            ),
        )
    return {"needs_clarification": True, "clarifying_question": question.question}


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
