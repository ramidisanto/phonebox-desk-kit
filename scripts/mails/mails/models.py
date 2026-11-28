"""Data types shared by the mail report modules."""

from dataclasses import dataclass

CATEGORIES = ("empresa", "oferta", "alerta", "acceso", "linkedin", "facu", "ruido")
NOTIFY_CATEGORIES = ("empresa", "alerta", "acceso")


@dataclass(frozen=True)
class Mail:
    id: str
    sender: str
    subject: str
    snippet: str
    unread: bool
    received_at: str = ""  # ISO 8601 UTC, from Gmail's internalDate


@dataclass(frozen=True)
class Classification:
    category: str
    company: str | None = None
    service: str | None = None
