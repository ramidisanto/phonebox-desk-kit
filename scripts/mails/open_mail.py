"""Opens in the PC browser the mail behind card N of the panel (PhoneBox shortcut "abrir-mail").

  open_mail.py N     N = 1-based card position sent by the panel widget
"""

import logging
import sys
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path

from mails.panel import PANEL_URL, post_json
from mails.panel_list import gmail_url, mail_id_at

HERE = Path(__file__).resolve().parent
PANEL_LIST = HERE / "data" / "panel_list.json"
LOG_FILE = HERE / "data" / "mails.log"

log = logging.getLogger("open_mail")


def parse_position(args: list[str]) -> int | None:
    try:
        return int(float(args[0]))  # the panel may send "3" or "3.0"
    except (IndexError, ValueError, OverflowError):
        return None


def main() -> int:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8")])
    position = parse_position(sys.argv[1:])
    mail_id = mail_id_at(PANEL_LIST, position) if position is not None else None
    if mail_id is None:
        log.warning("no mail at card position %r", position)
        post_json(f"{PANEL_URL}/api/notify", {"title": "Mails", "text": "No encontré ese mail; actualizá la lista",
                                              "level": "warn", "vibrate": False, "seconds": 4})
        return 1
    log.info("opening card %d in Gmail", position)
    webbrowser.open(gmail_url(mail_id))
    return 0


if __name__ == "__main__":
    sys.exit(main())
