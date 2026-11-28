"""Mail report for the PhoneBox panel.

  main.py --auth                 sign in to Gmail in the browser (once)
  main.py --dry-run --limit 20   classify the newest mails and print them; sends nothing to the panel
  main.py                        normal run (scheduled every 30 minutes)
"""

import argparse
import logging
import os
import sys
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

from mails.classify import ClassificationError, classify, run_claude
from mails.gmail_client import AuthRequired, get_service, list_inbox
from mails.panel import (
    PANEL_URL, build_contador, build_notifications, build_resumen, display_text, post_json, resumen_ids,
)
from mails.panel_list import save_panel_list
from mails.state import backfill_received, load_state, merge, new_mails, prune, save_state
from mails.tracker import build_suggestions, load_companies

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
SECRETS = PROJECT / "secrets"
CREDENTIALS = SECRETS / "gmail_credentials.json"
TOKEN = SECRETS / "gmail_token.json"
STATE = HERE / "data" / "state.json"
LOG_FILE = HERE / "data" / "mails.log"
PANEL_LIST = HERE / "data" / "panel_list.json"  # ids behind the panel cards; read by open_mail.py
TRACKER_ENV = "PHONEBOX_JOB_TRACKER"  # optional: path to a job-search tracker CSV (columns company, role, status)
INBOX_DAYS = 7
DEFAULT_LIMIT = 100

log = logging.getLogger("mails")


def tracker_path() -> Path | None:
    """The job tracker CSV from PHONEBOX_JOB_TRACKER, or None (no status suggestions) when it is not set."""
    value = os.environ.get(TRACKER_ENV, "").strip()
    return Path(value) if value else None


def setup_logging() -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[handler, logging.StreamHandler(sys.stderr)],
    )
    # Its INFO lines include the OAuth redirect with the authorization code.
    logging.getLogger("google_auth_oauthlib").setLevel(logging.WARNING)


def print_dry_run(state, fetched, suggestions) -> None:
    print(f"{'#':>2}  {'categoría':<9} {'leído':<5} texto que iría al panel")
    for n, mail in enumerate(fetched, 1):
        entry = state[mail.id]
        read = "no" if mail.unread else "sí"
        print(f"{n:>2}  {entry.category:<9} {read:<5} {display_text(entry)}")
        if mail.id in suggestions:
            print(f"{'':>19}→ {suggestions[mail.id]}")


def send_to_panel(state, unread_ids, new_entries, suggestions, first_run: bool) -> None:
    # the card list is replaced only when the panel got the new cards, so a tap never opens a different mail
    if post_json(f"{PANEL_URL}/api/push/mails.resumen", build_resumen(state, unread_ids)):
        save_panel_list(PANEL_LIST, resumen_ids(state, unread_ids))
    post_json(f"{PANEL_URL}/api/push/mails.contador", build_contador(state, unread_ids))
    if first_run:
        log.info("First run: no notifications for mails that were already in the inbox")
        return
    for note in build_notifications(new_entries, suggestions):
        post_json(f"{PANEL_URL}/api/notify", note)


def run(dry_run: bool, limit: int, allow_browser: bool) -> int:
    now = datetime.now(timezone.utc)
    service = get_service(CREDENTIALS, TOKEN, allow_browser)
    fetched = list_inbox(service, INBOX_DAYS, limit)
    previous = load_state(STATE)
    state = backfill_received(prune(previous, now), fetched)
    tracker = tracker_path()
    apps = load_companies(tracker) if tracker else []
    todo = new_mails(fetched, state)
    classified = classify(todo, sorted({a.company for a in apps}), run_claude)
    state = merge(state, todo, classified, now)
    if not dry_run:
        save_state(STATE, state)
    suggestions = build_suggestions(todo, classified, apps)
    counts = {c.category for c in classified.values()}
    log.info("fetched=%d new=%d categories=%s suggestions=%d", len(fetched), len(todo), sorted(counts), len(suggestions))
    if dry_run:
        print_dry_run(state, fetched, suggestions)
        return 0
    unread_ids = {m.id for m in fetched if m.unread}
    new_entries = {m.id: state[m.id] for m in todo}
    send_to_panel(state, unread_ids, new_entries, suggestions, first_run=not previous)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--auth", action="store_true", help="sign in to Gmail in the browser")
    parser.add_argument("--dry-run", action="store_true", help="print the classification; send nothing")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help="how many recent mails to read")
    args = parser.parse_args()
    setup_logging()
    try:
        return run(args.dry_run, max(1, args.limit), allow_browser=args.auth or args.dry_run)
    except AuthRequired as exc:
        log.error("%s", exc)
    except ClassificationError as exc:
        log.error("Classification failed, nothing was sent: %s", exc)
    except Exception:
        log.exception("Unexpected error")
    return 1


if __name__ == "__main__":
    sys.exit(main())
