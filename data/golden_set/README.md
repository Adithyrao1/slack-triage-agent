# Golden eval set

`golden_set.jsonl`, one JSON object per line:

```json
{"incident_text": "...", "severity": "critical", "category": "database"}
```

Labels should be derived from the actual reported impact/duration of the source postmortem the
example is based on (see `data/knowledge_base/README.md`), not guessed -- this is what makes the
eval harness (`triage_agent.eval.harness`) meaningful.

Status: populated — 21 examples, one per postmortem in `data/knowledge_base/postmortems/`
(excluding no incidents; every postmortem has exactly one golden example). Distribution:
severity {high: 14, critical: 6, medium: 1, low: 0}, category {database: 5, config_error: 4,
hardware_infra: 4, race_condition_failover: 3, security: 3, networking: 2}.

`incident_text` is written as a terse, first-person "we/our" Slack-style on-call report
(2-4 sentences, symptoms only, no company name, no resolution/impact numbers, no severity
words) — see `PROGRESS.md` at the project root for the full reasoning, edge cases, and (once
run) the eval harness's scored results. This file's own labels are derived from each
postmortem's own concluding severity assessment already written into its frontmatter/body,
not re-guessed independently.
