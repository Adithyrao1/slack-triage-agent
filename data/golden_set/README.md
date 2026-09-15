# Golden eval set

`golden_set.jsonl`, one JSON object per line:

```json
{"incident_text": "...", "severity": "critical", "category": "database"}
```

Labels should be derived from the actual reported impact/duration of the source postmortem the
example is based on (see `data/knowledge_base/README.md`), not guessed -- this is what makes the
eval harness (`triage_agent.eval.harness`) meaningful.

Status: not yet populated. Building this alongside the full knowledge base corpus is a follow-up
session; `golden_set.jsonl` is intentionally absent until then so the eval harness fails loudly
instead of silently running against an empty/fake set.
