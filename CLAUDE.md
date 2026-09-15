# CLAUDE.md — Slack-Native Incident Triage Multi-Agent System

## Project Goal
Build a portfolio-grade multi-agent system that triages incident reports posted in Slack.
The audience is technical interviewers for AI Engineer roles at startups — this must
demonstrate genuine multi-agent orchestration (conditional routing based on confidence and
severity, not a linear chain), RAG grounded in real data, measured/tracked evaluation, and a
real cloud-deployed system — not a toy chatbot demo that only ever ran on localhost.

This is a personal project by a backend engineer (Django/DRF, Redis, Celery, Docker, AWS
ECS/RDS/ElastiCache/VPC/IAM background; previously built a LangGraph + FAISS RAG platform
professionally, with Pydantic-enforced structured outputs to eliminate malformed LLM
responses, and a Kafka-based distributed payment system with Saga orchestration and DLQs).
Reuse those instincts where they genuinely fit — structured outputs, retry/DLQ-style
resilience for async work, idempotency for anything that could double-fire — but don't force
them in if a simpler approach is more appropriate here.

## Requirements

**LLM / embeddings:** I'll choose the specific LLM and embedding model myself during the
project. Design the code so the model choice is a config/env-var decision, not hardcoded —
don't lock in a specific provider or model in the architecture itself.

**Multi-agent orchestration:** must use LangGraph, with real conditional routing (at least:
a low-confidence path that asks a clarifying question instead of guessing, and a
high-severity path that escalates) — not just a linear sequence of LLM calls.

**RAG grounding:** the knowledge base must be built from real public sources, combining two
distinct document types rather than one flat corpus:
  1. **Past-incident postmortems** — e.g. sources like github.com/danluu/post-mortems, and
     engineering blogs from companies like Cloudflare, GitHub, CircleCI, incident.io.
     Paraphrased into our own words — never copied verbatim. Derive eval ground-truth labels
     (severity/category) from each postmortem's actual reported impact and duration, so
     evaluation is against real, defensible labels, not guesses. Aim for roughly 20-25
     incidents spanning a genuine mix of root-cause types (config errors, database issues,
     hardware/infra failures, race conditions/failovers) so categories are naturally diverse.
  2. **Generic remediation runbooks** — real, publicly available SRE/on-call runbooks (e.g.
     repos like durrello/incident-response-runbooks or Scoutflo-SRE-Playbooks, which organize
     step-by-step remediation guides by failure mode/service — database, compute, networking,
     security, etc.). Match a handful of these to the categories covered by the seeded
     postmortems, so retrieval can surface both "here's a similar past incident" and "here's
     the general remediation procedure for this failure mode." Paraphrase/adapt rather than
     copying large blocks verbatim, same as with the postmortems.
If good public runbooks can't be found for a given category, it's fine to write a short,
clearly-labeled synthetic runbook for that gap rather than forcing a bad match — just don't
let every runbook in the corpus be synthetic; the point is to ground most of it in real
material.

**Slack integration:** must be a real Slack app (Bolt SDK / Events API) connected to a
dedicated test workspace I create for this project — not a simulated chat UI standing in for
Slack.

**Evaluation & tracking:** must include a proper eval harness scored against the golden
labeled set, with runs tracked in MLflow (or an equivalent experiment tracker) so that
changes to prompts, models, or retrieval config produce a comparable history over time rather
than one-off print statements.

**Cloud deployment — non-negotiable:** this must end up as a real, working system deployed on
AWS, provisioned entirely through Terraform. This is a core deliverable, not a stretch goal —
I want to be able to talk through actual provisioned infrastructure in interviews, not just a
docker-compose setup. Within that constraint, optimize hard for minimal cost: cheapest viable
services/tiers, no resources left running by default, and flag estimated monthly cost before
provisioning anything that bills. Local-first development (e.g. docker-compose, local vector
store) is expected for day-to-day iteration and testing, but the finished project must have a
genuine cloud deployment behind it, stood up and torn down via Terraform.

**Resilience & correctness:** external calls (LLM, vector store, Slack API) should have
sensible timeouts/retries; a failed step shouldn't leave a Slack thread hanging with no
reply; Slack's webhook retries shouldn't cause duplicate processing.

**Code and structure:** figure out the folder structure, module boundaries, and setup
approach yourself, starting from this file — I don't want a prescribed layout. Use your
judgment on what a clean, idiomatic version of this project looks like.

## Definition of Done
- The full agent pipeline runs correctly end-to-end locally for fast iteration.
- The knowledge base is genuinely built from paraphrased real postmortems, with a golden set
  of labeled examples for evaluation.
- Running the eval harness produces a tracked, comparable record of accuracy over prompt/model
  changes.
- The system is deployed on real AWS infrastructure via Terraform, at minimal cost, and can be
  torn down cleanly.
- A README documents the architecture (as it actually ended up), how to run it locally, how to
  deploy it, and includes a short demo walkthrough.

## Working Style
Start each session by proposing a short plan for what you'll tackle, especially before writing
infrastructure code or provisioning anything that could bill. Keep the system in a working
state after each session rather than leaving it mid-refactor. Ask before creating any billed
AWS resource, and always state the estimated monthly cost first.