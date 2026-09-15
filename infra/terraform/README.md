# Terraform (not yet written)

Nothing is provisioned yet -- this is a placeholder for the cloud deployment milestone.

Per project ground rules: before writing any `.tf` that provisions a billed resource, propose
the module plan and state an estimated monthly cost first, and default to the cheapest viable
tier with nothing left running by default (i.e. an easy `terraform destroy` path).

Rough shape expected, to be refined when this phase starts:
- Compute for the Slack app + LangGraph pipeline: likely ECS Fargate (matches existing
  Django/DRF + ECS background) or a single Lambda behind API Gateway for the Events API webhook,
  whichever is cheaper at near-zero traffic -- Lambda is probably the better fit here since the
  workload is bursty/event-driven, not a always-on service.
- Vector store: self-managed OpenSearch on a small EC2 instance (or a container) is likely far
  cheaper than a managed OpenSearch Service domain for a low-traffic demo; managed OpenSearch's
  minimum instance-hours cost adds up fast for something meant to be torn down between demos.
- Secrets (LLM API key, Slack tokens): SSM Parameter Store (free tier) rather than Secrets Manager.
- MLflow tracking: local `file:` backend is fine for this project; no need to stand up a hosted
  tracking server.
