"""Production entrypoint: fronts the same Bolt `app` used locally with AWS Lambda + API
Gateway instead of Socket Mode. Slack calls the API Gateway endpoint directly over HTTPS
(signature-verified by Bolt itself via `slack_signing_secret`), no outbound WebSocket needed.

Set `STORE_BACKEND=dynamodb` (see `config.Settings`) when running this in Lambda -- the
in-memory idempotency/thread-context stores don't survive across separate invocations.
"""

from __future__ import annotations

from slack_bolt.adapter.aws_lambda import SlackRequestHandler

from triage_agent.slack.app import app

_handler = SlackRequestHandler(app=app)


def lambda_handler(event: dict, context) -> dict:
    return _handler.handle(event, context)
