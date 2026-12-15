# Slack Incident Triage Agent

A LangGraph pipeline that triages incident reports posted in Slack. It classifies category and
severity, asks follow-up questions when severity signals are missing, tags the on-call owner for
high-severity incidents, and drafts a response grounded in a RAG knowledge base of paraphrased
postmortems and remediation runbooks.

## Pipeline

```
Slack message
  |
  v
dedupe on event_id; ignore bot posts; is this a reply in a pending thread?
  |         yes: prepend the stored report, so the graph sees everything so far
  v
classify  (LLM -> category, preliminary severity, 3 severity signals)
  |
  +-- classification failed ---------------------------> escalate
  +-- any signal unknown (blast radius / duration / data loss)
  |        --> severity_intake: ask for the missing ones, save the thread, END
  +-- all signals known
           --> finalize_severity  (LLM applies the severity rubric to the signals)
                 +-- failed, or severity is high / critical --> escalate
                 +-- otherwise ----------------------------> retrieve

escalate  -> retrieve -> draft -> reply (tags the on-call owner for the category)
retrieve  -> draft -> reply
```

Step by step:

1. **Intake (Slack layer).** The event ID is checked against an idempotency store so Slack's
   redeliveries are dropped. Bot posts are ignored. A reply inside a thread that is waiting on
   answers has the stored original report prepended to it. Any other message starts a fresh run.
2. **classify.** One structured LLM call returns a category (`config_error`, `database`,
   `hardware_infra`, `race_condition_failover`, `networking`, `security`, `other`), a preliminary
   severity, and three severity signals: blast radius, estimated duration and data loss. A signal
   is left unknown unless the report states or clearly implies it. Category is never gated on
   confidence; it is always the best guess.
3. **Routing after classify.**
   - Classification failed: go to `escalate`, so a human sees it.
   - Any signal unknown: go to `severity_intake`.
   - All signals known: go to `finalize_severity`.
4. **severity_intake.** Builds one question per missing signal, posts them in the thread and
   stores the report text for that thread. The run ends here.
5. **finalize_severity.** A second LLM call decides the final severity using only the severity
   rubric (in `graph/nodes.py`) and the known signals, not the tone of the report.
6. **Routing after severity.** `high` and `critical` (configurable via `high_severity_levels`)
   or a failed call go to `escalate`. Everything else goes to `retrieve`.
7. **escalate.** Marks the run as escalated. The Slack reply tags whoever owns the category in
   `data/on_call_directory.json` (a user, or a user group if the ID starts with `S`), or falls
   back to "paging on-call".
8. **retrieve.** Embeds the report and searches FAISS separately for postmortems and runbooks,
   filtered to the classified category, `retrieval_top_k` each.
9. **draft.** A structured LLM call writes a summary, ordered recommended actions and the
   postmortems and runbooks it used, only from the retrieved context.
10. **Reply.** Posted in the thread. If anything raises, a fallback message asks an on-call
    engineer to look manually, so a thread never hangs.

### Example

Round 1, the engineer posts:

> prod-api is returning 500s for every customer. Primary Postgres is at max_connections and
> new connections are being refused.

- `classify` returns category `database`, blast radius `global_all_users`, duration unknown,
  data loss unknown.
- Two signals are missing, so `severity_intake` replies with questions about estimated duration
  and data loss, and the thread is saved.

Round 2, the engineer replies in the thread: "about 40 minutes so far, no data loss".

- The stored report and the reply are combined and re-run from `classify`. All three signals are
  now known: global, 40 minutes, no data loss.
- `finalize_severity` applies the rubric: broad reach, under 2 hours, no data loss, so `high`.
- High severity routes to `escalate`, and the reply tags the owner for `database`.
- `retrieve` pulls database postmortems and the connection-exhaustion runbook.
- `draft` replies with the severity and category, a summary, numbered actions from the runbook,
  and the similar incidents and runbooks it drew from.

If round 1 had also stated the duration and that no data was lost, the graph would have skipped
the questions and gone straight from `classify` to `finalize_severity`.

## Components

- **Graph** (`src/triage_agent/graph/`): LangGraph. `build.py` holds the wiring, `nodes.py` the
  node logic and routing functions.
- **LLM** (`llm/client.py`): any OpenAI-compatible endpoint, configured through env vars
  (DeepSeek by default). Every call is validated against a Pydantic schema and retried on
  malformed output.
- **RAG** (`rag/`): sentence-transformers embeddings in a local FAISS index. `rag/ingest.py`
  builds it from `data/knowledge_base/`: paraphrased postmortems and matching runbooks.
- **Slack** (`slack/`): Bolt app over Socket Mode, with in-memory idempotency and thread-context
  stores.
- **Eval** (`eval/`): `data/eval_set/` holds 120 labeled reports (severity and category), none
  derived from the KB so retrieval can't see the answer. Labels are synthetic and rubric-derived.
  `harness.py` scores the full graph and logs to MLflow, reporting preliminary and final severity
  accuracy separately. `category_baselines.py` compares majority class, embeddings + logistic
  regression, and the LLM classifier on the category task.

## Category classification experiment (in progress)

Compares ways of predicting the incident category on the 120-item eval set
(`data/eval_set/eval_set.jsonl`, 6 categories, synthetic reports not derived from the KB).
Embedding classifiers are L2-normalized embeddings into logistic regression (C=10), scored with
stratified 5-fold cross-validation repeated over 10 seeds. Each method is one MLflow run
(experiment `category-baselines`) logging accuracy, macro-F1 with its std across seeds, per-class
F1 and recall, a confusion matrix, per-item predictions and seconds per example.

| Method | Accuracy | Macro-F1 (mean +/- std) | s/example (CPU) |
|---|---|---|---|
| Majority class | 0.175 | 0.050 | - |
| all-MiniLM-L6-v2 + LogReg | 0.701 | 0.702 +/- 0.021 | 0.015 |
| bge-small-en-v1.5 + LogReg | 0.688 | 0.686 +/- 0.031 | 0.033 |
| NLI zero-shot (facebook/bart-large-mnli, 7 labels incl. `other`) | 0.542 (single run) | 0.621 (single run) | 2.4 |
| NLI zero-shot (facebook/bart-large-mnli, 6 labels, `other` dropped; ablation) | 0.667 (single run) | 0.664 (single run) | 2.4 |
| LLM zero-shot (`classify_node`, qwen2.5:7b-instruct via Ollama, CPU) | 0.725 (single run) | 0.773 (single run) | 28.8 (full LLM call, not embed-only) |

- bge-small is not better than MiniLM (1.6 points lower, inside seed noise) and about 2x slower,
  so MiniLM stays the default.
- Both embedding models confuse `networking` with `config_error`, `database` with
  `race_condition_failover`, and `hardware_infra` with `database` or `networking`.
- 20 items are misclassified by both models on every seed; some plausibly fit two categories, so
  part of the ceiling is label ambiguity. Reviewing those labels is still to do.
- LLM leg: qwen2.5:7b-instruct scores 0.725 accuracy, about 2.4 points above MiniLM + LogReg, but this
  is one deterministic pass with no seed spread, so treat it as roughly on par. It predicted `other` for
  13 reports (a class absent from the eval set) and returned invalid output once (`error`, counted wrong).
  The prompt lists no category definitions; the model only sees the enum in the JSON schema.
- NLI leg: facebook/bart-large-mnli scores each category as a hypothesis ("This incident was caused by
  a database problem.") and picks the most entailed one. Given the same 7 labels as the LLM, it scores
  0.542 accuracy, 18 points below Qwen (McNemar exact p = 0.0001; Qwen alone is right on 27 items,
  BART alone on 5). The catch-all hypothesis ("...caused by something else") takes 30 of 120
  predictions. Dropping `other` lifts it to 0.667, but that is still below both Qwen (0.725, not
  significant: p = 0.19) and MiniLM + LogReg (0.701), and its macro-F1 (0.664) trails Qwen by 11
  points. It mostly confuses `database` with `hardware_infra` and `config_error`. It is about 12x
  faster than Qwen on CPU (2.4 vs 28.8 s/report), but here it does not beat the LLM.
- Still open: a prompt variant with category definitions, more embedding models, and a severity version
  of the same comparison.

MLflow screenshots of these runs are in `docs/screenshots/mlflow/`.

```bash
uv run python -m triage_agent.eval.category_baselines \
    --embedding-models sentence-transformers/all-MiniLM-L6-v2 BAAI/bge-small-en-v1.5
uv run python -m triage_agent.eval.category_baselines --methods nli                  # bart-large-mnli
uv run python -m triage_agent.eval.category_baselines --methods nli --nli-no-other   # ablation
```

## Setup

Requires [uv](https://docs.astral.sh/uv/) and an API key for your LLM provider.

```bash
cp .env.example .env   # set LLM_API_KEY and the Slack tokens
uv sync
uv run pytest -q
```

Build the vector index:

```bash
uv run python -m triage_agent.rag.ingest
```

Run the eval harness and view results:

```bash
uv run python -m triage_agent.eval.harness
uv run python -m triage_agent.eval.category_baselines
uv run mlflow ui
```

Run the Slack app (needs a Slack app with Socket Mode enabled):

```bash
uv run python -m triage_agent
```
