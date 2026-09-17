"""Throwaway stub "responder" bots for the on-call-tagging demo -- NOT part of the real triage
pipeline. Each one is its own tiny Slack App, invited into the incident channel alongside the
real triage bot, that just acknowledges being @-mentioned with a canned reply. They exist only
to demonstrate the escalate-and-tag flow without building real per-category remediation agents,
which is explicitly out of scope for this project.

Socket Mode only, local/demo-time -- these are never deployed to AWS, since they don't do any
real work and aren't part of the Definition of Done's cloud deployment.

The actual category -> bot mapping used by the real triage bot lives in
`data/on_call_directory.json`, keyed by each bot's Slack user ID (not by the team names below
-- those are just for readability here). Set that file's placeholder values to the Bot User ID
of whichever team you invite for that category.

Configure each bot via a pair of env vars (in `.env`): `<TEAM>_BOT_TOKEN` and
`<TEAM>_BOT_APP_TOKEN`, using the team names in `TEAMS` below. A team with either var unset is
skipped, so you don't have to stand up all 4 to try this out.

Run alongside the main app: `python -m triage_agent.slack.stub_responder_bots`
"""

from __future__ import annotations

import logging
import os
import threading

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

logger = logging.getLogger(__name__)

_stop = threading.Event()

TEAMS = {
    "INFRA": "hardware_infra / networking",
    "DATA": "database",
    "APPSEC": "security",
    "PLATFORM": "config_error / race_condition_failover / other",
}


def _run_stub_bot(team: str, description: str) -> None:
    bot_token = os.environ.get(f"{team}_BOT_TOKEN")
    app_token = os.environ.get(f"{team}_BOT_APP_TOKEN")
    if not bot_token or not app_token:
        logger.warning("Skipping stub bot %s (%s) -- %s_BOT_TOKEN / %s_BOT_APP_TOKEN not set", team, description, team, team)
        return

    app = App(token=bot_token)

    @app.event("app_mention")
    def handle_mention(event: dict, say) -> None:
        say(text="Task received, will be processed.", thread_ts=event.get("thread_ts") or event["ts"])

    logger.info("Starting stub bot %s (%s)", team, description)
    # .start() installs a SIGINT handler, which only works in the main thread -- since each
    # bot runs in its own worker thread here, use .connect() (non-blocking) instead and just
    # keep the thread parked; the socket client itself runs its own background thread(s).
    SocketModeHandler(app, app_token).connect()
    _stop.wait()


def main() -> None:
    load_dotenv()
    logging.basicConfig(level=logging.INFO, force=True)

    threads = [
        threading.Thread(target=_run_stub_bot, args=(team, description), daemon=True)
        for team, description in TEAMS.items()
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


if __name__ == "__main__":
    main()
