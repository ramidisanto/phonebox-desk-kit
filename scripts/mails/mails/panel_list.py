"""The ids behind the mail cards on the panel, kept on the PC (the panel only knows positions)."""

import json
import logging
import os
import re
from pathlib import Path

log = logging.getLogger(__name__)

GMAIL_ID = re.compile(r"[0-9a-f]{8,32}")
GMAIL_MAIL_URL = "https://mail.google.com/mail/u/0/#all/{id}"


def save_panel_list(path: Path, ids: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"version": 1, "ids": ids}), encoding="utf-8")
    os.replace(tmp, path)


def mail_id_at(path: Path, position: int) -> str | None:
    """Id of the card at a 1-based position; None if the list, the position or the id is not valid."""
    try:
        ids = json.loads(path.read_text(encoding="utf-8"))["ids"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        log.warning("panel list unavailable: %s", type(exc).__name__)
        return None
    if not isinstance(ids, list) or not 1 <= position <= len(ids):
        return None
    mail_id = ids[position - 1]
    return mail_id if isinstance(mail_id, str) and GMAIL_ID.fullmatch(mail_id) else None


def gmail_url(mail_id: str) -> str:
    return GMAIL_MAIL_URL.format(id=mail_id)
