import logging

from mails.panel import build_contador, build_notifications, build_resumen, card_ids, display_text, post_json
from mails.state import StoredMail


def entry(category, sender="Globant <rrhh@globant.example>", subject="Entrevista", company=None, service=None):
    return StoredMail(category, company, service, sender, subject, "2026-11-27T20:00:00+00:00")


def test_resumen_includes_only_unread_important_mails():
    state = {"a": entry("empresa"), "b": entry("ruido"), "c": entry("alerta")}
    payload = build_resumen(state, card_ids(state, unread_ids={"a", "b"}, mode="claude"))
    assert payload["value"] == 1
    assert [i["value"] for i in payload["items"]] == ["Empresa"]


def test_access_mail_never_shows_subject_with_code():
    item = entry("acceso", sender="Google <no-reply@accounts.google.com>", subject="Tu código es 123456", service="Google")
    assert display_text(item) == "Llegó un acceso de Google"
    payload = build_resumen({"x": item}, ["x"])
    assert "123456" not in str(payload)


def test_access_mail_without_service_uses_sender_name():
    item = entry("acceso", sender="Banco <alertas@banco.example>", subject="Clave 9999")
    assert display_text(item) == "Llegó un acceso de Banco"


def test_contador_counts_unread_mails_per_category():
    state = {"a": entry("empresa"), "b": entry("empresa"), "c": entry("ruido"), "d": entry("facu")}
    payload = build_contador(state, unread_ids={"a", "b", "c"}, mode="claude")
    assert payload["items"] == [{"label": "Empresa", "value": 2}, {"label": "Ruido", "value": 1}]
    assert payload["value"] == 3


def test_notifications_only_for_new_mails_in_notify_categories():
    new = {"a": entry("empresa"), "b": entry("oferta"), "c": entry("acceso", service="GitHub", subject="code 1")}
    notes = build_notifications(new, suggestions={}, mode="claude")
    assert [n["title"] for n in notes] == ["Empresa", "Acceso"]
    assert all(n["vibrate"] is True for n in notes)
    assert "code 1" not in str(notes)


def test_notification_includes_tracker_suggestion():
    notes = build_notifications({"a": entry("empresa")}, suggestions={"a": "Globant está en 'applied': ¿pasarla a interview?"}, mode="claude")
    assert "¿pasarla a interview?" in notes[0]["text"]


def test_post_json_returns_false_and_logs_when_panel_is_down(caplog):
    with caplog.at_level(logging.WARNING):
        ok = post_json("http://127.0.0.1:9/api/push/test", {"value": 1}, timeout=1)
    assert ok is False
    assert "could not reach the panel" in caplog.text

def test_access_mail_ignores_service_that_carries_a_code():
    # Arrange
    mail = entry("acceso", sender="Google <no-reply@accounts.google.com>", service="Google code 483921")
    # Act
    text = display_text(mail)
    # Assert
    assert text == "Llegó un acceso de Google"


def test_access_mail_ignores_service_that_carries_a_link():
    # Arrange
    mail = entry("acceso", sender="Google <no-reply@accounts.google.com>", service="https://evil.example/login")
    # Act
    text = display_text(mail)
    # Assert
    assert text == "Llegó un acceso de Google"


def test_access_mail_hides_sender_name_that_carries_a_code():
    # Arrange
    mail = entry("acceso", sender='"Code 123456 http://x" <a@b.com>', service=None)
    # Act
    text = display_text(mail)
    # Assert
    assert text == "Llegó un acceso de un servicio"

def test_resumen_items_carry_sender_subject_category_and_arrival_for_the_cards():
    # Arrange
    item = StoredMail("empresa", "Globant", None, "Globant <rrhh@globant.example>", "Entrevista",
                      "2026-11-27T20:00:00+00:00", received_at="2026-11-27T19:00:00+00:00")
    # Act
    payload = build_resumen({"a": item}, ["a"])
    # Assert
    card = payload["items"][0]
    assert (card["sender"], card["subject"], card["category"], card["received"]) == (
        "Globant", "Entrevista", "empresa", "2026-11-27T19:00:00+00:00")


def test_resumen_card_for_access_mail_hides_the_real_subject():
    # Arrange
    item = entry("acceso", sender="Google <no-reply@accounts.google.com>", subject="Tu código es 123456",
                 service="Google")
    # Act
    card = build_resumen({"x": item}, ["x"])["items"][0]
    # Assert
    assert (card["sender"], card["subject"]) == ("Google", "Llegó un acceso de Google")


def test_resumen_ids_follow_the_card_order_newest_arrival_first():
    # Arrange
    def arrived(at):
        return StoredMail("empresa", None, None, "a@b.com", "x", "2026-11-27T20:00:00+00:00", received_at=at)

    state = {"old": arrived("2026-11-26T10:00:00+00:00"), "new": arrived("2026-11-27T10:00:00+00:00"),
             "read": arrived("2026-11-27T11:00:00+00:00")}
    # Act
    ids = card_ids(state, unread_ids={"old", "new"}, mode="claude")
    # Assert
    assert ids == ["new", "old"]
