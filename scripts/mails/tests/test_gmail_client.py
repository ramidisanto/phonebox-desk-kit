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
