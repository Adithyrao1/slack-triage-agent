# Slack-Native Incident Triage Multi-Agent System

A LangGraph multi-agent pipeline that triages incident reports posted in Slack: classifies
severity/category, asks a clarifying question when it isn't confident, escalates high-severity
incidents, and drafts a response grounded in a RAG knowledge base of paraphrased real postmortems
and remediation runbooks.

See [CLAUDE.md](CLAUDE.md) for the full project brief/requirements this was built against.

## Architecture

```
Slack message --> classify --(confidence < threshold)--> clarify --> reply, END
                     |                                                (wait for human answer)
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
- **RAG**: local sentence-transformers embeddings (`src/triage_agent/rag/embeddings.py`) into
  OpenSearch k-NN (`src/triage_agent/rag/vectorstore.py`), same engine locally
  (docker-compose) and in AWS. `src/triage_agent/rag/ingest.py` loads
  `data/knowledge_base/{postmortems,runbooks}/*.md`.
- **Slack**: Bolt app (`src/triage_agent/slack/app.py`), Socket Mode for local dev (no public
  URL needed), an in-memory idempotency store keyed on Slack's `event_id` so retried deliveries
  don't double-triage, and a guaranteed reply (even on failure) so a thread never hangs.
- **Eval**: `src/triage_agent/eval/harness.py` scores the graph against
  `data/golden_set/golden_set.jsonl` and logs params/metrics/predictions to MLflow
  (`mlruns/` locally) so prompt/model/retrieval changes are comparable over time.

## Status

Scaffolded and wired end-to-end with placeholder content; not yet populated with the real
corpus/credentials:

- [x] Repo structure, config, LLM client, RAG plumbing, LangGraph pipeline, Slack app, eval
      harness — all in place and unit-tested (routing logic + idempotency).
- [x] One example postmortem + runbook checked in to prove the ingest format.
- [ ] Full ~20-25 postmortem + matched runbook corpus, paraphrased from real sources.
- [ ] `data/golden_set/golden_set.jsonl` populated with real derived labels.
- [ ] Real Slack test workspace + app (none exists yet).
- [ ] Terraform / AWS deployment (`infra/terraform/README.md` has the rough plan only).

## Local setup

Requires [uv](https://docs.astral.sh/uv/), Docker, and an API key for your chosen LLM provider.

```bash
cp .env.example .env   # fill in LLM_API_KEY at minimum
docker compose up -d   # OpenSearch + Dashboards
uv sync
uv run pytest -q
```

Ingest the knowledge base once OpenSearch is up:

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
