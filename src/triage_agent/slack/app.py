"""Slack Bolt app: the only layer that knows about Slack's event shapes.

Wires incoming messages into the triage graph and posts the result back into the thread. A
failed graph run still gets a reply (never leaves the thread hanging), and duplicate Slack
redeliveries are dropped via the idempotency store before the graph is ever invoked.

A first message in a channel always starts a fresh triage. If that run ends up needing a
clarifying answer (missing blast radius / duration / data loss -- category is always a
best-guess, never gated behind a confidence check), the thread's incident text is recorded in
`thread_context_store`; the next reply in that same thread is appended to it and the combined
text is re-run through the graph from scratch, so each round has everything established so far
instead of being classified in isolation. A reply in any other thread (or a stale/expired
entry, or once a run reaches a final answer) falls back to starting a new triage.
"""

from __future__ import annotations

import logging

from slack_bolt import App

from triage_agent.config import get_settings
from triage_agent.graph.build import build_graph
from triage_agent.slack.stores import get_idempotency_store, get_on_call_directory, get_thread_context_store

logger = logging.getLogger(__name__)

settings = get_settings()
app = App(token=settings.slack_bot_token, signing_secret=settings.slack_signing_secret)
graph = build_graph()
idempotency_store = get_idempotency_store()
thread_context_store = get_thread_context_store()
on_call_directory = get_on_call_directory()


@app.middleware
def log_all_incoming(logger, body, next):
    logger.info("RAW INCOMING PAYLOAD: %s", body)
    next()


@app.event("message")
def handle_message(event: dict, say, ack) -> None:
    ack()

    event_id = event.get("event_id") or event.get("client_msg_id") or ""
    if event_id and idempotency_store.already_processed(event_id):
        logger.info("Skipping duplicate delivery of event %s", event_id)
        return
    if event_id:
        idempotency_store.mark_processed(event_id)

    if event.get("bot_id") or event.get("subtype") == "bot_message":
        return  # ignore our own / other bots' (e.g. the stub on-call responders') posts to
        # avoid loops -- a normal bot-user post carries `bot_id` with no subtype at all;
        # `subtype == "bot_message"` alone only catches legacy incoming-webhook-style posts

    thread_ts = event.get("thread_ts") or event["ts"]
    is_reply = bool(event.get("thread_ts")) and event["thread_ts"] != event["ts"]

    try:
        prior_context = thread_context_store.get(thread_ts) if is_reply else None
        incident_text = (
            f"{prior_context}\n\nAdditional info from on-call engineer: {event.get('text', '')}"
            if prior_context is not None
            else event.get("text", "")
        )

        result = graph.invoke(
            {
                "incident_text": incident_text,
                "channel_id": event["channel"],
                "thread_ts": thread_ts,
                "user_id": event.get("user", ""),
            }
        )

        if result.get("needs_clarification"):
            thread_context_store.set(thread_ts, incident_text)
        else:
            thread_context_store.clear(thread_ts)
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
        mention = on_call_directory.mention_for(classification.category)
        paging = f"paging {mention}." if mention else "paging on-call."
        lines.append(f":rotating_light: *Escalated* -- high severity, {paging}")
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

    Production instead uses `lambda_handler.py`, which fronts this same `app` with Bolt's AWS
    Lambda adapter behind API Gateway -- see that module and `infra/` (Terraform).
    """
    logging.basicConfig(level=logging.INFO, force=True)
    # Bolt's own logger snapshots the root level at App() construction time (import time,
    # before this function ever runs) rather than following it live, so basicConfig alone
    # never reaches it -- has to be set directly.
    app.logger.setLevel(logging.INFO)

    from slack_bolt.adapter.socket_mode import SocketModeHandler

    if not settings.slack_app_token:
        raise RuntimeError("SLACK_APP_TOKEN is required to run in socket mode for local dev.")
    SocketModeHandler(app, settings.slack_app_token).start()


if __name__ == "__main__":
    main()
