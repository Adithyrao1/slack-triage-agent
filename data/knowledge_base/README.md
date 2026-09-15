# Knowledge base

Two document types, one retrieval index (`triage_agent.rag.ingest`), filterable by `doc_type`:

- `postmortems/` — paraphrased summaries of real public incident postmortems (danluu/post-mortems,
  Cloudflare/GitHub/CircleCI/incident.io engineering blogs, etc.). Golden eval labels
  (`severity`/`category`) are derived from each postmortem's actually reported impact and duration.
- `runbooks/` — paraphrased generic remediation runbooks matched to the categories the postmortems
  cover, so retrieval can surface "similar past incident" + "general remediation procedure"
  together. A runbook may be clearly-labeled synthetic only where no good public match exists for a
  category — most of the set should trace back to real material.

## File format

One markdown file per document, YAML frontmatter + body:

```markdown
---
doc_id: pm-2023-config-outage-001
title: Config push caused full API outage
category: config_error
---
Paraphrased summary of the incident: what happened, root cause, impact/duration, resolution...
```

`category` must be one of the `Category` values in `src/triage_agent/models.py`.

Status: only placeholder example docs are checked in so far (`postmortems/example.md`,
`runbooks/example.md`) to prove the ingest format. The full ~20-25 postmortem + matched runbook
corpus is curated in a follow-up session.
