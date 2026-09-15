# Slack-Native Incident Triage Multi-Agent System

A LangGraph multi-agent pipeline that triages incident reports posted in Slack: classifies
severity/category, asks a clarifying question when it isn't confident, escalates high-severity
incidents, and drafts a response grounded in a RAG knowledge base of paraphrased real postmortems
and remediation runbooks.

See [CLAUDE.md](CLAUDE.md) for the full project brief/requirements this was built against.

## Architecture (current implementation)

```
Slack message --> classify --(confidence < threshold)--> clarify --> reply, END
                     |                                                (dead end for now — see
                     |                                                 target design below)
                     |--(severity high/critical)--> escalate --> retrieve --> draft --> reply
                     |
                     '--(else)---------------------> retrieve --> draft --> reply
```

- **Orchestration**: LangGraph (`src/triage_agent/graph/`) — `classify` always runs first;
  `route_after_classification` is the single place the conditional routing lives. A
  classification failure also fails safe into `escalate` rather than silently dropping the
  report.
- **LLM**: provider-agnostic client (`src/triage_agent/llm/client.py`) over any OpenAI-compatible
  endpoint, defaulting to DeepSeek. Every call asks for a Pydantic schema
  (`src/triage_agent/models.py`) and validates the response, retrying a few times before failing
  loudly — no free-text parsing.
- **RAG**: local sentence-transformers embeddings (`src/triage_agent/rag/embeddings.py`) into a
  FAISS index (`src/triage_agent/rag/vectorstore.py`) — no server to run; the index + metadata
  persist as plain files (`data/vector_store/`, gitignored) that will live in S3 for the AWS
  deployment. `src/triage_agent/rag/ingest.py` loads `data/knowledge_base/{postmortems,runbooks}/*.md`.
- **Slack**: Bolt app (`src/triage_agent/slack/app.py`), Socket Mode for local dev (no public
  URL needed), an in-memory idempotency store keyed on Slack's `event_id` so retried deliveries
  don't double-triage, and a guaranteed reply (even on failure) so a thread never hangs.
- **Eval**: `src/triage_agent/eval/harness.py` scores the graph against
  `data/golden_set/golden_set.jsonl` and logs params/metrics/predictions to MLflow
  (`mlruns/` locally) so prompt/model/retrieval changes are comparable over time.

## Target architecture (design — not yet implemented)

Finalized design for the next round of work, ahead of writing the code:

![Graph flow](docs/architecture/graph-flow.svg)

- **Clarify becomes a real loop, not a dead end.** Uses LangGraph's `interrupt()` +
  a checkpointer keyed by the Slack thread's `ts`, so the run genuinely pauses and resumes when
  the human replies in-thread, instead of the current graph treating every reply as a brand-new,
  context-free invocation.
- **Escalate notifies by role, not just a flag.** A small on-call directory maps
  category + severity to a responsible person/group, notified over Slack (no email — avoids
  standing up SES for something Slack already solves natively).
- **Retrieval gets a quality gate.** After `retrieve`, a routing check on the top similarity score
  decides between `draft` (confident match) and an honest "no close match found" reply — instead
  of always drafting a recommendation, even from irrelevant retrieved documents.
- **Knowledge-base curation loop**, triggered when that gate finds nothing relevant: the category
  owner is asked for a remedy, an LLM normalizes their raw reply into a structured runbook draft,
  and `kb_approvers` review it via Slack Block Kit buttons. Approved → embedded and appended to the
  FAISS index, written to S3. Rejected → discarded, with the approver's reason passed back so the
  submitter can revise and resubmit — no separate review states to track beyond that.

![AWS architecture](docs/architecture/aws-architecture.svg)

- Slack's Events API + interactivity payloads hit API Gateway → a container-image Lambda running
  the same Bolt app (bundles sentence-transformers, so it needs a container image rather than a
  zip package).
- No vector database server at all: the FAISS index + metadata are just files in the same S3
  bucket as the KB corpus, loaded into Lambda memory at cold start. No EC2, no VPC, no managed
  search domain — one less category of thing to provision, pay for, or forget to tear down.
- DynamoDB holds the three bits of durable key-value state that don't fit an in-memory dict once
  there's more than one Lambda instance: Slack event idempotency, LangGraph checkpoints for the
  clarify loop, and pending KB-gap records.
- The KB-approval path is decoupled through SQS (+ DLQ): approving a runbook enqueues the
  embed-and-append work to a second Lambda, so a slow embedding call can't stall the Slack
  button-click ack, and a failed write lands in the DLQ instead of silently vanishing.
- Estimated cost at demo traffic: every component here — API Gateway, Lambda x2, SQS, DynamoDB,
  S3, SSM — is within AWS's free tier or a few cents/month. Nothing in this design bills while
  idle, so there's no "remember to stop the instance" step between demos.

## Status

Scaffolded and wired end-to-end with placeholder content; not yet populated with the real
corpus/credentials, and not yet updated to match the target design above:

- [x] Repo structure, config, LLM client, RAG plumbing, LangGraph pipeline, Slack app, eval
      harness — all in place and unit-tested (routing logic + idempotency).
- [x] One example postmortem + runbook checked in to prove the ingest format.
- [x] Target architecture finalized (clarify loop, role-based escalation, retrieval gate, KB-gap
      curation flow, AWS deployment shape) — see diagrams above; not yet implemented in code.
- [ ] Full ~20-25 postmortem + matched runbook corpus, paraphrased from real sources.
- [ ] `data/golden_set/golden_set.jsonl` populated with real derived labels.
- [ ] Real Slack test workspace + app (none exists yet).
- [ ] Terraform / AWS deployment (`infra/terraform/README.md` has the rough plan only).

## Local setup

Requires [uv](https://docs.astral.sh/uv/) and an API key for your chosen LLM provider. No Docker
needed — the vector store is an in-process FAISS index, not a service to run.

```bash
cp .env.example .env   # fill in LLM_API_KEY at minimum
uv sync
uv run pytest -q
```

Ingest the knowledge base (builds `data/vector_store/`):

```bash
uv run python -m triage_agent.rag.ingest
```

Run the eval harness (needs `data/golden_set/golden_set.jsonl` populated first):

```bash
uv run python -m triage_agent.eval.harness
uv run mlflow ui  # view tracked runs at http://localhost:5000
```

Run the Slack app locally (needs a Slack app + Socket Mode enabled — see status above):

```bash
uv run python -m triage_agent
```

## Deployment

Not yet stood up. Per project ground rules, Terraform for any billed AWS resource comes with an
estimated monthly cost stated up front before provisioning anything — see
`infra/terraform/README.md` for the current (unbuilt) plan.
