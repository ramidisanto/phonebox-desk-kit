"""The ids behind the mail cards on the panel, kept on the PC (the panel only knows slot numbers).

Each regular run builds a new list with a new revision. A card is named by its ref = revision * 100 + position, so a
gesture made on a list the PC already replaced is refused instead of reaching a different mail. Dismissing a card
empties its slot (same revision) instead of shifting the others.
"""

import json
import logging
import os
import re
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path

from mails.models import MODES

log = logging.getLogger(__name__)

GMAIL_ID = re.compile(r"[0-9a-f]{8,32}")
GMAIL_MAIL_URL = "https://mail.google.com/mail/u/0/#all/{id}"
VERSION = 2
MAX_REV = 999  # refs stay below 100000 (revision * 100 + position 1..15)


@dataclass(frozen=True)
class PanelList:
    slots: tuple[str | None, ...]  # card n is slots[n - 1]; None = dismissed
    unread: tuple[str, ...]  # unread mail ids, for the counter
    mode: str  # classifier mode of the run that built the cards
    rev: int = 0  # list revision; 0 = written before revisions existed


def card_ref(rev: int, position: int) -> int:
    """What a card sends to the PC: its list revision and its 1-based position, in one number."""
    return rev * 100 + position


def next_rev(previous: "PanelList | None") -> int:
    return previous.rev % MAX_REV + 1 if previous else 1


def save_panel_list(path: Path, panel: PanelList) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"version": VERSION, "slots": list(panel.slots), "unread": list(panel.unread), "mode": panel.mode,
               "rev": panel.rev}
    # a temp name of its own: the scheduled run and a gesture from the panel may save at the same time
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f"{path.stem}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(payload))
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _valid_id(value: object) -> bool:
    return isinstance(value, str) and GMAIL_ID.fullmatch(value) is not None


def _parse(raw: dict) -> PanelList:
    if raw.get("version") == 1:  # written before slots existed: every card was unread
        ids = tuple(raw["ids"])
        return PanelList(slots=ids, unread=ids, mode="none")
    return PanelList(slots=tuple(raw["slots"]), unread=tuple(raw["unread"]), mode=raw["mode"], rev=raw.get("rev", 0))


def load_panel_list(path: Path) -> PanelList | None:
    """The saved card list; None if it is missing, unreadable or holds anything that is not a Gmail id."""
    try:
        panel = _parse(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, KeyError, TypeError, AttributeError) as exc:
        log.warning("panel list unavailable: %s", type(exc).__name__)
        return None
    slots_ok = all(s is None or _valid_id(s) for s in panel.slots)
    rev_ok = isinstance(panel.rev, int) and not isinstance(panel.rev, bool) and 0 <= panel.rev <= MAX_REV
    if not slots_ok or not rev_ok or not all(_valid_id(i) for i in panel.unread) or panel.mode not in MODES:
        log.warning("panel list rejected: unexpected content")
        return None
    return panel


def mail_id_at(panel: PanelList, position: int) -> str | None:
    """Id of the card at a 1-based position; None outside the list or for a dismissed card."""
    if not 1 <= position <= len(panel.slots):
        return None
    return panel.slots[position - 1]


def mail_id_for(panel: PanelList, ref: int) -> str | None:
    """Id behind a card ref; None if the ref belongs to another list revision or to an empty slot."""
    rev, position = divmod(ref, 100)
    return mail_id_at(panel, position) if rev == panel.rev else None


def without(panel: PanelList, position: int) -> PanelList:
    """The same list with that card dismissed (its slot emptied); the other cards keep their numbers."""
    mail_id = mail_id_at(panel, position)
    if mail_id is None:
        return panel
    slots = tuple(None if n == position else s for n, s in enumerate(panel.slots, 1))
    return replace(panel, slots=slots, unread=tuple(i for i in panel.unread if i != mail_id))


def gmail_url(mail_id: str) -> str:
    return GMAIL_MAIL_URL.format(id=mail_id)
