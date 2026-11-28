"""Data types shared by the mail report modules."""

from dataclasses import dataclass

AI_CATEGORIES = ("empresa", "oferta", "alerta", "acceso", "linkedin", "facu", "ruido")  # what `claude` may answer
CATEGORIES = (*AI_CATEGORIES, "mail")  # mail = unclassified (no-AI mode)
MODES = ("none", "claude")  # none: no AI, mails stay unclassified; claude: classified with `claude -p`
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
