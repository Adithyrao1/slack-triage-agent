"""Slack Bolt app: the only layer that knows about Slack's event shapes.

Wires incoming messages into the triage graph and posts the result back into
the thread. A failed graph run still gets a reply (never leaves the thread
hanging), and duplicate Slack redeliveries are dropped via the idempotency
store before the graph is ever invoked.
"""

from __future__ import annotations

import logging

from slack_bolt import App

from triage_agent.config import get_settings
from triage_agent.graph.build import build_graph
from triage_agent.slack.idempotency import InMemoryIdempotencyStore

logger = logging.getLogger(__name__)

settings = get_settings()
app = App(token=settings.slack_bot_token, signing_secret=settings.slack_signing_secret)
graph = build_graph()
idempotency_store = InMemoryIdempotencyStore()


@app.event("message")
def handle_message(event: dict, say, ack) -> None:
    ack()

    event_id = event.get("event_id") or event.get("client_msg_id") or ""
    if event_id and idempotency_store.already_processed(event_id):
        logger.info("Skipping duplicate delivery of event %s", event_id)
        return
    if event_id:
        idempotency_store.mark_processed(event_id)

    if event.get("subtype") == "bot_message":
        return  # ignore our own / other bots' posts to avoid loops

    thread_ts = event.get("thread_ts") or event["ts"]

    try:
        result = graph.invoke(
            {
                "incident_text": event.get("text", ""),
                "channel_id": event["channel"],
                "thread_ts": thread_ts,
                "user_id": event.get("user", ""),
            }
        )
    except Exception:
        logger.exception("Triage graph failed for event %s", event_id)
        say(
            text="Something went wrong triaging this report -- an on-call engineer should take a manual look.",
            thread_ts=thread_ts,
        )
        return

    say(text=_format_reply(result), thread_ts=thread_ts)


def _format_reply(result: dict) -> str:
    if result.get("needs_clarification"):
        return f":question: {result['clarifying_question']}"

    classification = result["classification"]
    response = result["response"]

    lines = []
    if result.get("escalated"):
        lines.append(":rotating_light: *Escalated* -- high severity, paging on-call.")
    lines.append(f"*Severity:* {classification.severity} | *Category:* {classification.category}")
    lines.append(response.summary)
    if response.recommended_actions:
        lines.append("*Recommended actions:*")
        lines.extend(f"  {i + 1}. {action}" for i, action in enumerate(response.recommended_actions))
    if response.similar_incidents:
        lines.append(f"*Similar past incidents:* {', '.join(response.similar_incidents)}")
    if response.runbook_references:
        lines.append(f"*Runbooks referenced:* {', '.join(response.runbook_references)}")
    return "\n".join(lines)


def main() -> None:
    """Local dev entrypoint: Socket Mode, so no public URL/tunnel is needed.

    The real deployment (Terraform, later) fronts `app` with Bolt's Flask/FastAPI
    Events API adapter behind a public HTTPS endpoint instead of Socket Mode.
    """
    from slack_bolt.adapter.socket_mode import SocketModeHandler

    if not settings.slack_app_token:
        raise RuntimeError("SLACK_APP_TOKEN is required to run in socket mode for local dev.")
    SocketModeHandler(app, settings.slack_app_token).start()


if __name__ == "__main__":
    main()
