"""Builds the PhoneBox payloads and sends them through the local webhooks."""

import json
import logging
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable

from mails.models import CATEGORIES, NOTIFY_CATEGORIES
from mails.panel_list import card_ref
from mails.state import StoredMail

log = logging.getLogger(__name__)

PANEL_URL = "http://127.0.0.1:8765"
MAX_RESUMEN_ITEMS = 15
SAFE_LABEL = re.compile(r"[\w .&'-]{1,40}")
LABELS = {
    "empresa": "Empresa", "oferta": "Oferta", "alerta": "Alerta", "acceso": "Acceso",
    "linkedin": "LinkedIn", "facu": "Facu", "ruido": "Ruido", "mail": "Mail",
}
LEVELS = {"empresa": "ok", "alerta": "error", "acceso": "warn"}


def sender_name(sender: str) -> str:
    match = re.match(r'\s*"?([^"<]+?)"?\s*<', sender)
    return match.group(1).strip() if match else sender.strip()


def safe_label(text: str | None) -> str | None:
    """A short service name, or None when the text could carry a code or a link."""
    if not text or not SAFE_LABEL.fullmatch(text) or re.search(r"\d{4,}", text):
        return None
    lowered = text.lower()
    if any(marker in lowered for marker in ("://", "www.", "@")):
        return None
    return text


def _access_name(entry: StoredMail) -> str:
    return safe_label(entry.service) or safe_label(sender_name(entry.sender)) or "un servicio"


def display_text(entry: StoredMail) -> str:
    """Panel text for a mail; access mails never show their subject (it may carry a code)."""
    if entry.category == "acceso":
        return f"Llegó un acceso de {_access_name(entry)}"
    return f"{sender_name(entry.sender)}: {entry.subject}"


def _item(entry: StoredMail) -> dict:
    is_access = entry.category == "acceso"
    item = {
        "label": display_text(entry),
        "value": LABELS[entry.category],
        "sender": _access_name(entry) if is_access else sender_name(entry.sender),
        "subject": display_text(entry) if is_access else entry.subject,
        "category": entry.category,
        "received": entry.received_at or entry.seen_at,
    }
    if entry.category in LEVELS:
        item["level"] = LEVELS[entry.category]
    return item


def _arrival(entry: StoredMail) -> str:
    return entry.received_at or entry.seen_at


def card_ids(state: dict[str, StoredMail], unread_ids: set[str], mode: str) -> list[str]:
    """Ids behind the panel cards, newest arrival first: every unread mail, minus noise when classified by AI."""
    shown = [i for i, e in state.items() if i in unread_ids and not (mode == "claude" and e.category == "ruido")]
    return sorted(shown, key=lambda mail_id: _arrival(state[mail_id]), reverse=True)[:MAX_RESUMEN_ITEMS]


def build_resumen(state: dict[str, StoredMail], slots: list[str | None], rev: int = 0) -> dict:
    """Cards for the filled slots; each keeps its slot number (pos) and sends its ref (list revision + pos)."""
    items = [{**_item(state[mail_id]), "pos": n, "ref": card_ref(rev, n)} for n, mail_id in enumerate(slots, 1)
             if mail_id is not None and mail_id in state]
    return {"value": len(items), "sub": "sin leer" if items else "Nada sin leer", "items": items}


def build_contador(state: dict[str, StoredMail], unread_ids: set[str], mode: str) -> dict:
    if mode == "none":
        unread = [e for i, e in state.items() if i in unread_ids]
        access = sum(1 for e in unread if e.category == "acceso")
        return {"value": len(unread), "items": [{"label": "No leídos", "value": len(unread)},
                                                {"label": "Accesos", "value": access}]}
    counts = {c: 0 for c in CATEGORIES}
    for mail_id, entry in state.items():
        if mail_id in unread_ids:
            counts[entry.category] += 1
    items = [{"label": LABELS[c], "value": n} for c, n in counts.items() if n]
    return {"value": sum(counts.values()), "items": items}


def _plain_notification(entry: StoredMail) -> dict:
    is_access = entry.category == "acceso"
    return {"title": "Acceso" if is_access else "Mail nuevo", "text": display_text(entry),
            "level": "warn" if is_access else "info", "vibrate": True, "page": "mails"}


def build_notifications(new_entries: dict[str, StoredMail], suggestions: dict[str, str], mode: str) -> list[dict]:
    if mode == "none":
        return [_plain_notification(e) for e in new_entries.values()]
    notes = []
    for mail_id, entry in new_entries.items():
        if entry.category not in NOTIFY_CATEGORIES:
            continue
        text = display_text(entry)
        if mail_id in suggestions:
            text = f"{text} · {suggestions[mail_id]}"
        notes.append({
            "title": LABELS[entry.category], "text": text,
            "level": LEVELS[entry.category], "vibrate": True, "page": "mails",
        })
    return notes


def post_json(url: str, payload: dict, timeout: float = 5) -> bool:
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return 200 <= response.status < 300
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        log.warning("could not reach the panel at %s: %s", url, exc)
        return False


def panel_is_up(url: str = PANEL_URL, timeout: float = 3) -> bool:
    """True when the PhoneBox agent answers (it starts with Windows, a little after the user signs in)."""
    try:
        with urllib.request.urlopen(f"{url}/api/push", timeout=timeout) as response:
            return 200 <= response.status < 300
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def wait_for_panel(probe: Callable[[], bool], timeout_sec: float = 300, interval_sec: float = 10,
                   sleep: Callable[[float], None] = time.sleep) -> bool:
    """Polls until the agent answers or timeout_sec passes; False means it never answered."""
    waited = 0.0
    while not probe():
        if waited >= timeout_sec:
            return False
        sleep(interval_sec)
        waited += interval_sec
    return True
