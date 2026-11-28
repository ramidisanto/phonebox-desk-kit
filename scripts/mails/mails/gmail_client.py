"""Read-only Gmail access: lists inbox metadata (sender, subject, snippet, unread). Never reads bodies."""

import html
import logging
from datetime import datetime, timezone
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from mails.models import Mail

log = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
PAGE_SIZE = 100


class AuthRequired(Exception):
    """Gmail needs an interactive sign-in (run main.py --auth)."""


def get_service(credentials_path: Path, token_path: Path, allow_browser: bool):
    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError as exc:
            log.warning("Gmail token could not be refreshed: %s", exc)
            creds = None
    if not creds or not creds.valid:
        if not allow_browser:
            raise AuthRequired("Gmail sign-in expired or missing; run: main.py --auth")
        if not credentials_path.exists():
            raise AuthRequired(f"OAuth client file not found: {credentials_path}")
        flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path), SCOPES)
        creds = flow.run_local_server(port=0)
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def received_iso(internal_date: str) -> str:
    """Gmail's internalDate (epoch milliseconds, as text) as an ISO 8601 UTC timestamp; '' when unusable."""
    try:
        return datetime.fromtimestamp(int(internal_date) / 1000, tz=timezone.utc).isoformat()
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def _header(headers: list[dict], name: str) -> str:
    return next((h.get("value", "") for h in headers if h.get("name", "").lower() == name.lower()), "")


def list_inbox(service, days: int, limit: int) -> list[Mail]:
    """Newest inbox messages from the last `days` days, metadata only."""
    ids: list[str] = []
    page_token = None
    while len(ids) < limit:
        response = service.users().messages().list(
            userId="me", q=f"in:inbox newer_than:{days}d",
            maxResults=min(PAGE_SIZE, limit - len(ids)), pageToken=page_token,
        ).execute()
        ids.extend(m["id"] for m in response.get("messages", []))
        page_token = response.get("nextPageToken")
        if not page_token:
            break
    mails = []
    for mail_id in ids:
        msg = service.users().messages().get(
            userId="me", id=mail_id, format="metadata", metadataHeaders=["From", "Subject"],
            fields="id,labelIds,snippet,internalDate,payload/headers",
        ).execute()
        headers = msg.get("payload", {}).get("headers", [])
        mails.append(Mail(
            id=msg["id"],
            sender=_header(headers, "From"),
            subject=_header(headers, "Subject"),
            snippet=html.unescape(msg.get("snippet", "")),
            unread="UNREAD" in msg.get("labelIds", []),
            received_at=received_iso(msg.get("internalDate", "")),
        ))
    return mails
