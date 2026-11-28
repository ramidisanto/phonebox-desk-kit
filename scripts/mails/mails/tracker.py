"""Read-only access to the job search tracker CSV."""

import csv
import logging
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from mails.models import Classification, Mail

log = logging.getLogger(__name__)

MIN_NAME_LENGTH = 3


@dataclass(frozen=True)
class Application:
    company: str
    role: str
    status: str


def load_companies(csv_path: Path) -> list[Application]:
    """Return the applications in the tracker; an empty list when the file is missing."""
    if not csv_path.exists():
        log.warning("Job tracker not found: %s", csv_path)
        return []
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        return [
            Application(
                company=(row.get("company") or "").strip(),
                role=(row.get("role") or "").strip(),
                status=(row.get("status") or "").strip(),
            )
            for row in csv.DictReader(f)
            if (row.get("company") or "").strip()
        ]


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def _compact(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _normalize(text))


def _sender_domain_labels(sender: str) -> set[str]:
    match = re.search(r"@([A-Za-z0-9.-]+)", sender)
    if not match:
        return set()
    return {label.lower() for label in match.group(1).split(".")}


def match_company(sender: str, subject: str, apps: list[Application]) -> Application | None:
    """Find the application whose company appears in the sender or subject (whole words only)."""
    text = _normalize(f"{sender} {subject}")
    domain_labels = _sender_domain_labels(sender)
    candidates = sorted(
        (a for a in apps if len(_compact(a.company)) >= MIN_NAME_LENGTH),
        key=lambda a: len(a.company),
        reverse=True,
    )
    for app in candidates:
        name = _normalize(app.company)
        if re.search(rf"(?<![a-z0-9]){re.escape(name)}(?![a-z0-9])", text):
            return app
        if _compact(app.company) in domain_labels:
            return app
    return None


def build_suggestions(
    mails: list[Mail], classified: dict[str, Classification], apps: list[Application]
) -> dict[str, str]:
    """For company replies that match an application, suggest a status update (the CSV is never edited)."""
    suggestions = {}
    for mail in mails:
        result = classified.get(mail.id)
        if result is None or result.category != "empresa":
            continue
        app = match_company(mail.sender, f"{mail.subject} {result.company or ''}", apps)
        if app:
            suggestions[mail.id] = (
                f"{app.company} ({app.role}) está en '{app.status}' en el tracker: ¿actualizar el estado?"
            )
    return suggestions
