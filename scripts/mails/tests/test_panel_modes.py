from mails.classify import unclassified
from mails.models import Classification, Mail
from mails.panel import build_contador, build_notifications, build_resumen, card_ids
from mails.state import StoredMail


def stored(category, received_at, subject="Hola", sender="Ana <ana@example.com>", service=None):
    return StoredMail(category, None, service, sender, subject, "2026-11-28T10:00:00+00:00", received_at=received_at)


def test_unclassified_marks_every_mail_as_mail():
    # Arrange
    mails = [Mail("a1", "x@example.com", "Hola", "", True), Mail("b2", "y@example.com", "Chau", "", False)]
    # Act
    result = unclassified(mails)
    # Assert
    assert result == {"a1": Classification("mail"), "b2": Classification("mail")}


def test_card_ids_none_mode_includes_all_unread_newest_first():
    # Arrange
    state = {"old": stored("mail", "2026-11-26T10:00:00+00:00"), "noise": stored("ruido", "2026-11-28T09:00:00+00:00"),
             "code": stored("acceso", "2026-11-27T10:00:00+00:00")}
    # Act
    ids = card_ids(state, unread_ids={"old", "noise", "code"}, mode="none")
    # Assert
    assert ids == ["noise", "code", "old"]


def test_card_ids_claude_mode_excludes_noise():
    # Arrange
    state = {"old": stored("mail", "2026-11-26T10:00:00+00:00"), "noise": stored("ruido", "2026-11-28T09:00:00+00:00")}
    # Act
    ids = card_ids(state, unread_ids={"old", "noise"}, mode="claude")
    # Assert
    assert ids == ["old"]


def test_resumen_skips_empty_slots_and_keeps_positions():
    # Arrange
    state = {"a": stored("mail", "2026-11-28T09:00:00+00:00"), "c": stored("mail", "2026-11-28T08:00:00+00:00")}
    # Act
    payload = build_resumen(state, ["a", None, "c"])
    # Assert
    assert [i["pos"] for i in payload["items"]] == [1, 3]
    assert payload["value"] == 2


def test_contador_none_mode_counts_unread_and_access():
    # Arrange
    state = {"a": stored("mail", ""), "b": stored("mail", ""), "c": stored("acceso", ""), "d": stored("mail", "")}
    # Act
    payload = build_contador(state, unread_ids={"a", "b", "c"}, mode="none")
    # Assert
    assert payload == {"value": 3, "items": [{"label": "No leídos", "value": 3}, {"label": "Accesos", "value": 1}]}


def test_none_mode_notifies_every_new_mail():
    # Arrange
    new = {"a": stored("mail", ""), "b": stored("acceso", "", service="GitHub")}
    # Act
    notes = build_notifications(new, suggestions={}, mode="none")
    # Assert
    assert [(n["title"], n["level"], n["vibrate"]) for n in notes] == [("Mail nuevo", "info", True), ("Acceso", "warn", True)]


def test_none_mode_notification_for_access_hides_code():
    # Arrange
    new = {"a": stored("acceso", "", subject="Tu código es 123456", sender="Google <no-reply@accounts.google.com>")}
    # Act
    notes = build_notifications(new, suggestions={}, mode="none")
    # Assert
    assert "123456" not in str(notes)
