"""Remembers which mails were already classified (no snippets or bodies are stored)."""

import json
import logging
import os
import re
import unicodedata
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path

from mails.models import Classification, Mail

log = logging.getLogger(__name__)

MAX_AGE_DAYS = 30
# A subject that looks like it carries a login code or link is treated as an access mail: its subject is never
# stored or shown. Without AI (--classifier none) this rule is the only guard, so it errs on hiding: a few ordinary
# mails ("Confirmá tu turno", "Claude Code") show as "Llegó un acceso de X". Codes are 6-8 digits or 3+3 with a space
# or dash; four digits alone are left alone so years and invoice numbers still show (a PIN is caught by its word).
ACCESS_SUBJECT = re.compile(
    r"(?i)\b(c[oó]digos?|codes?|verif\w*|one[- ]time|otp|2fa|contrase[nñ]as?|passwords?|claves?|pin|tokens?|"
    r"inicio de sesi[oó]n|sign[- ]in|log[- ]?in|reset\w*|restablec\w*|confirm\w*|magic link|enlace de acceso|"
    r"security|seguridad)\b|(?<!\d)\d{6,8}(?!\d)|(?<!\d)\d{3}[ -]\d{3}(?!\d)"
)


def _category(classification: Classification, subject: str) -> str:
    normalized = unicodedata.normalize("NFC", subject)  # "ó" may arrive as "o" + combining accent
    return "acceso" if ACCESS_SUBJECT.search(normalized) else classification.category


@dataclass(frozen=True)
class StoredMail:
    category: str
    company: str | None
    service: str | None
    sender: str
    subject: str
    seen_at: str
    received_at: str = ""  # entries saved before this field existed load with ""


def load_state(path: Path) -> dict[str, StoredMail]:
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return {mail_id: StoredMail(**fields) for mail_id, fields in raw["mails"].items()}
    except (json.JSONDecodeError, KeyError, TypeError, AttributeError) as exc:
        backup = path.with_name(f"{path.stem}.corrupt-{datetime.now():%Y%m%d-%H%M%S}.json")
        path.replace(backup)
        log.warning("State file was unreadable (%s); moved it to %s and starting fresh", exc, backup)
        return {}


def save_state(path: Path, state: dict[str, StoredMail]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    payload = {"version": 1, "mails": {mail_id: asdict(entry) for mail_id, entry in state.items()}}
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def new_mails(fetched: list[Mail], state: dict[str, StoredMail]) -> list[Mail]:
    return [m for m in fetched if m.id not in state]


def merge(
    state: dict[str, StoredMail], mails: list[Mail], classified: dict[str, Classification], now: datetime
) -> dict[str, StoredMail]:
    def stored(m: Mail) -> StoredMail:
        category = _category(classified[m.id], m.subject)
        return StoredMail(
            category=category,
            company=classified[m.id].company,
            service=classified[m.id].service,
            sender=m.sender,
            subject="" if category == "acceso" else m.subject,  # may carry a code
            seen_at=now.isoformat(),
            received_at=m.received_at,
        )

    added = {m.id: stored(m) for m in mails if m.id in classified}
    return {**state, **added}


def backfill_received(state: dict[str, StoredMail], fetched: list[Mail]) -> dict[str, StoredMail]:
    """Copy Gmail's arrival time onto stored entries that were saved without it."""
    arrivals = {m.id: m.received_at for m in fetched if m.received_at}
    return {
        mail_id: replace(entry, received_at=arrivals[mail_id])
        if not entry.received_at and mail_id in arrivals else entry
        for mail_id, entry in state.items()
    }


def prune(state: dict[str, StoredMail], now: datetime) -> dict[str, StoredMail]:
    limit = now - timedelta(days=MAX_AGE_DAYS)
    return {k: v for k, v in state.items() if datetime.fromisoformat(v.seen_at) >= limit}
