"""Marks as read in Gmail the mail behind card N of the panel and removes the card (PhoneBox shortcut
"descartar-mail", sent when a card is swiped away). open_mail.py does the same after opening the mail.

  dismiss_mail.py REF   REF = card ref sent by the panel widget (list revision * 100 + 1-based position)
"""

import logging
import sys
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path

from mails.dismiss import dismiss_at
from mails.gmail_client import AuthRequired, get_service
from mails.panel import PANEL_URL, post_json
from mails.panel_list import gmail_url, load_panel_list, mail_id_for
from mails.state import load_state

HERE = Path(__file__).resolve().parent
SECRETS = HERE.parent.parent / "secrets"
CREDENTIALS = SECRETS / "gmail_credentials.json"
TOKEN = SECRETS / "gmail_token.json"
STATE = HERE / "data" / "state.json"
PANEL_LIST = HERE / "data" / "panel_list.json"
LOG_FILE = HERE / "data" / "mails.log"
NOTICE_SEC = 4
STALE_TEXT = "La lista cambió; tocá la tarjeta de nuevo"

log = logging.getLogger("dismiss_mail")


def parse_position(args: list[str]) -> int | None:
    try:
        return int(float(args[0]))  # the panel may send "3" or "3.0"
    except (IndexError, ValueError, OverflowError):
        return None


def setup_logging() -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8")])


def notice(text: str) -> None:
    post_json(f"{PANEL_URL}/api/notify",
              {"title": "Mails", "text": text, "level": "warn", "vibrate": False, "seconds": NOTICE_SEC})


def _open(position: int | None) -> bool:
    panel = load_panel_list(PANEL_LIST)
    mail_id = mail_id_for(panel, position) if panel and position is not None else None
    if mail_id is None:
        log.warning("no mail for card ref %r", position)
        stale = panel is not None and position is not None and position // 100 != panel.rev
        notice(STALE_TEXT if stale else "No encontré ese mail; actualizá la lista")
        return False
    log.info("opening card %d in Gmail", position)
    webbrowser.open(gmail_url(mail_id))
    return True


def run(position: int | None, open_first: bool) -> int:
    """Opens the mail first when asked (a tap), then marks it as read and removes its card."""
    if open_first and not _open(position):
        return 1
    if position is None:
        log.warning("dismiss without a card position")
        return 1
    try:
        service = get_service(CREDENTIALS, TOKEN, allow_browser=False)
        result = dismiss_at(position, PANEL_LIST, load_state(STATE), service, post_json)
    except AuthRequired as exc:
        log.error("%s", exc)
        notice("Hay que volver a iniciar sesión en Gmail")
        return 1
    except Exception as exc:  # never show mail text or server details on the panel
        log.error("could not mark card %d as read: %s", position, type(exc).__name__)
        notice("No pude marcarlo como leído")
        return 1
    if result == "stale":
        log.info("card %d belongs to an older list; nothing marked", position)
        notice(STALE_TEXT)
        return 1
    log.info("card %d %s", position, "marked as read" if result == "done" else "was already dismissed")
    return 0


def main() -> int:
    setup_logging()
    return run(parse_position(sys.argv[1:]), open_first=False)


if __name__ == "__main__":
    sys.exit(main())
