# Terraform (not yet written)

Nothing is provisioned yet -- this is a placeholder for the cloud deployment milestone. The
target shape is finalized (see `../../docs/architecture/aws-architecture.svg`); this file tracks
it in text.

Per project ground rules: before writing any `.tf` that provisions a billed resource, propose
the module plan and state an estimated monthly cost first, and default to the cheapest viable
tier with nothing left running by default (i.e. an easy `terraform destroy` path).

Finalized shape:
- Compute: API Gateway (HTTP API) in front of a container-image Lambda running the Bolt app
  (event-driven Events API + interactivity, not an always-on service -- and a container image
  because it bundles sentence-transformers/torch, too large for a zip package), plus a second
  container-image Lambda triggered by SQS for the KB-approval embed/write step.
- Vector store: FAISS, not a database service. The index + metadata are just files in the same S3
  bucket as the KB corpus, loaded into Lambda memory at cold start -- no EC2, no VPC, no managed
  search domain, and nothing that bills while idle.
- State: DynamoDB for the small bits of durable key-value state a stateless Lambda needs across
  invocations -- Slack event idempotency, LangGraph clarify-loop checkpoints, pending KB-gap
  records.
- Async decoupling: SQS + DLQ between "runbook approved in Slack" and "embedded into the FAISS
  index", so a slow embedding call can't stall the button-click ack, and a failed write lands in
  the DLQ instead of silently vanishing.
- Secrets (LLM API key, Slack tokens): SSM Parameter Store (free tier) rather than Secrets Manager.
- MLflow tracking: local `file:` backend is fine for this project; no need to stand up a hosted
  tracking server.

Estimated cost at demo traffic: every piece above is within AWS's free tier or a few cents/month --
there's no persistent compute or managed database in this design, so nothing to remember to stop
between demos.
