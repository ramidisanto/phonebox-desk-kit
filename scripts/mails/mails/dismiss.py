"""Dismisses one panel card: marks its mail as read in Gmail and sends the cards again without it."""

from collections.abc import Callable
from pathlib import Path

from mails.gmail_client import mark_read
from mails.panel import PANEL_URL, build_contador, build_resumen
from mails.panel_list import load_panel_list, mail_id_for, save_panel_list, without
from mails.state import StoredMail

Post = Callable[[str, dict], bool]


def dismiss_at(ref: int, panel_list_path: Path, state: dict[str, StoredMail], service, post: Post) -> str:
    """'done'; 'stale' when the card comes from a list the PC already replaced; 'empty' when that card is already
    dismissed or unknown. Gmail is touched only for 'done'."""
    panel = load_panel_list(panel_list_path)
    if panel is None:
        return "empty"
    if ref // 100 != panel.rev:
        return "stale"
    mail_id = mail_id_for(panel, ref)
    if mail_id is None:
        return "empty"
    mark_read(service, mail_id)
    remaining = without(panel, ref % 100)
    # the list is replaced only when the panel got the new cards, so a later gesture never names a different mail
    if post(f"{PANEL_URL}/api/push/mails.resumen", build_resumen(state, list(remaining.slots), remaining.rev)):
        save_panel_list(panel_list_path, remaining)
    post(f"{PANEL_URL}/api/push/mails.contador", build_contador(state, set(remaining.unread), remaining.mode))
    return "done"
