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

Status: full corpus populated — 21 postmortems + 7 runbooks (28 docs total) spanning
config_error, database, hardware_infra, race_condition_failover, networking, and security,
sourced from real public postmortems/blogs (Cloudflare, AWS, GitHub, GitLab, OVHcloud, Google
Cloud, Meta, Capital One, Knight Capital, CircleCI, Basecamp, Salesforce, Foursquare, DynamoDB)
and real runbook repos (durrello/incident-response-runbooks, Scoutflo-SRE-Playbooks,
aws-samples/aws-incident-response-playbooks, AWS Well-Architected Framework) where a good public
match existed; one runbook (`rb-race_condition_failover-splitbrain-recovery.md`) is
clearly-labeled synthetic since no public split-brain-recovery runbook was found. Every file's
`source` frontmatter field cites where it came from.

Two duplicate incidents were caught and deduped after independent research agents each sourced
the same real event into two different categories: GitHub's Oct 2018 network-partition/split-brain
incident (kept under `race_condition_failover`, removed from `networking`) and Cloudflare's July
17, 2020 backbone-router incident (kept under `config_error` as the better root-cause fit, removed
from `networking`) — this is why `networking` ends up with only 2 postmortems rather than being
even with the other categories. `golden_set.jsonl` is now populated (see
`data/golden_set/README.md`).
