"""Builds the PhoneBox payloads and sends them through the local webhooks."""

import json
import logging
import re
import urllib.error
import urllib.request

from mails.models import CATEGORIES, NOTIFY_CATEGORIES
from mails.state import StoredMail

log = logging.getLogger(__name__)

PANEL_URL = "http://127.0.0.1:8765"
MAX_RESUMEN_ITEMS = 15
SAFE_LABEL = re.compile(r"[\w .&'-]{1,40}")
LABELS = {
    "empresa": "Empresa", "oferta": "Oferta", "alerta": "Alerta", "acceso": "Acceso",
    "linkedin": "LinkedIn", "facu": "Facu", "ruido": "Ruido",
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


def _important(state: dict[str, StoredMail], unread_ids: set[str]) -> list[tuple[str, StoredMail]]:
    """Unread non-noise mails, newest arrival first (the order of the panel cards)."""
    important = [(i, e) for i, e in state.items() if i in unread_ids and e.category != "ruido"]
    return sorted(important, key=lambda pair: pair[1].received_at or pair[1].seen_at, reverse=True)


def resumen_ids(state: dict[str, StoredMail], unread_ids: set[str]) -> list[str]:
    """Mail ids in the same order as the cards sent in build_resumen (kept on the PC, never sent)."""
    return [mail_id for mail_id, _ in _important(state, unread_ids)[:MAX_RESUMEN_ITEMS]]


def build_resumen(state: dict[str, StoredMail], unread_ids: set[str]) -> dict:
    important = _important(state, unread_ids)
    return {
        "value": len(important),
        "sub": "sin leer" if important else "Nada importante sin leer",
        "items": [_item(e) for _, e in important[:MAX_RESUMEN_ITEMS]],
    }


def build_contador(state: dict[str, StoredMail], unread_ids: set[str]) -> dict:
    counts = {c: 0 for c in CATEGORIES}
    for mail_id, entry in state.items():
        if mail_id in unread_ids:
            counts[entry.category] += 1
    items = [{"label": LABELS[c], "value": n} for c, n in counts.items() if n]
    return {"value": sum(counts.values()), "items": items}


def build_notifications(new_entries: dict[str, StoredMail], suggestions: dict[str, str]) -> list[dict]:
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
