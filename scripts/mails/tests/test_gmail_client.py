from datetime import datetime, timezone

from mails.gmail_client import received_iso


def test_received_iso_converts_gmail_internal_date_to_utc_iso():
    # Arrange
    moment = datetime(2026, 11, 27, 22, 0, tzinfo=timezone.utc)
    internal_date = str(int(moment.timestamp() * 1000))
    # Act
    result = received_iso(internal_date)
    # Assert
    assert result == moment.isoformat()


def test_received_iso_returns_empty_text_for_a_missing_or_bad_date():
    assert received_iso("") == ""
    assert received_iso("not-a-number") == ""


import json as _json

import pytest

from fakes import FakeGmail
from mails.gmail_client import AuthRequired, get_service, mark_read


def test_mark_read_only_removes_unread_label():
    # Arrange
    service = FakeGmail()
    # Act
    mark_read(service, "18c2f0a1b2c3d4e5")
    # Assert
    assert service.modified == [("me", "18c2f0a1b2c3d4e5", {"removeLabelIds": ["UNREAD"]})]


def test_get_service_requires_auth_when_token_lacks_modify_scope(tmp_path):
    # Arrange
    token = tmp_path / "token.json"
    token.write_text(_json.dumps({
        "token": "t", "refresh_token": "r", "client_id": "c", "client_secret": "s",
        "token_uri": "https://oauth2.googleapis.com/token",
        "scopes": ["https://www.googleapis.com/auth/gmail.readonly"], "expiry": "2999-01-01T00:00:00Z",
    }), encoding="utf-8")
    # Act / Assert
    with pytest.raises(AuthRequired):
        get_service(tmp_path / "credentials.json", token, allow_browser=False)


def test_get_service_leaves_an_unchanged_token_file_alone(tmp_path):
    # Arrange: a valid token with the right scope, on a file nobody may write (a write here would raise)
    import os
    import stat

    token = tmp_path / "token.json"
    token.write_text(_json.dumps({
        "token": "t", "refresh_token": "r", "client_id": "c", "client_secret": "s",
        "token_uri": "https://oauth2.googleapis.com/token",
        "scopes": ["https://www.googleapis.com/auth/gmail.modify"], "expiry": "2999-01-01T00:00:00Z",
    }), encoding="utf-8")
    os.chmod(token, stat.S_IREAD)
    try:
        # Act
        service = get_service(tmp_path / "credentials.json", token, allow_browser=False)
    finally:
        os.chmod(token, stat.S_IREAD | stat.S_IWRITE)
    # Assert
    assert service is not None
