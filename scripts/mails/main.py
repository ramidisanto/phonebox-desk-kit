"""Mail report for the PhoneBox panel.

  main.py --auth                 sign in to Gmail in the browser (once)
  main.py --dry-run --limit 20   read the newest mails and print them; sends nothing to the panel
  main.py                        normal run (scheduled every 30 minutes and at sign-in)
  main.py --classifier claude    also label each new mail with `claude -p` (uses your Claude plan)

Without --classifier (or with "none") no AI is used: mails stay unlabeled and access mails are still hidden.
"""

import argparse
import logging
import os
import sys
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

from mails.classify import ClassificationError, classify, run_claude, unclassified
from mails.gmail_client import AuthRequired, get_service, list_inbox
from mails.models import MODES
from mails.panel import (
    PANEL_URL, build_contador, build_notifications, build_resumen, card_ids, display_text, panel_is_up, post_json,
    wait_for_panel,
)
from mails.panel_list import PanelList, load_panel_list, next_rev, save_panel_list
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


def send_to_panel(state, unread_ids, new_entries, suggestions, first_run: bool, mode: str) -> None:
    panel = PanelList(slots=tuple(card_ids(state, unread_ids, mode)), unread=tuple(sorted(unread_ids)), mode=mode,
                      rev=next_rev(load_panel_list(PANEL_LIST)))
    # the card list is replaced only when the panel got the new cards; gestures on the old list are refused
    if post_json(f"{PANEL_URL}/api/push/mails.resumen", build_resumen(state, list(panel.slots), panel.rev)):
        save_panel_list(PANEL_LIST, panel)
    post_json(f"{PANEL_URL}/api/push/mails.contador", build_contador(state, unread_ids, mode))
    if first_run:
        log.info("First run: no notifications for mails that were already in the inbox")
        return
    for note in build_notifications(new_entries, suggestions, mode):
        post_json(f"{PANEL_URL}/api/notify", note)


def run(dry_run: bool, limit: int, allow_browser: bool, mode: str = "none") -> int:
    if not dry_run and not allow_browser and not wait_for_panel(panel_is_up):
        log.warning("The panel agent did not answer; reading the mails anyway")
    now = datetime.now(timezone.utc)
    service = get_service(CREDENTIALS, TOKEN, allow_browser)
    fetched = list_inbox(service, INBOX_DAYS, limit)
    previous = load_state(STATE)
    state = backfill_received(prune(previous, now), fetched)
    tracker = tracker_path() if mode == "claude" else None
    apps = load_companies(tracker) if tracker else []
    todo = new_mails(fetched, state)
    if mode == "claude":
        classified = classify(todo, sorted({a.company for a in apps}), run_claude)
    else:
        classified = unclassified(todo)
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
    # without AI every new unread mail is worth a notice; with AI the categories decide (as before)
    new_entries = {m.id: state[m.id] for m in todo if mode == "claude" or m.unread}
    send_to_panel(state, unread_ids, new_entries, suggestions, first_run=not previous, mode=mode)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--auth", action="store_true", help="sign in to Gmail in the browser")
    parser.add_argument("--dry-run", action="store_true", help="print the classification; send nothing")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help="how many recent mails to read")
    parser.add_argument("--classifier", choices=MODES, default="none",
                        help="none: no AI, mails stay unlabeled (default); claude: label them with `claude -p`")
    args = parser.parse_args()
    setup_logging()
    try:
        return run(args.dry_run, max(1, args.limit), allow_browser=args.auth or args.dry_run, mode=args.classifier)
    except AuthRequired as exc:
        log.error("%s", exc)
    except ClassificationError as exc:
        log.error("Classification failed, nothing was sent: %s", exc)
    except Exception:
        log.exception("Unexpected error")
    return 1


if __name__ == "__main__":
    sys.exit(main())
