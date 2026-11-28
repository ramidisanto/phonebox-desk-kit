from datetime import datetime, timezone

from push_demo import demo_payloads

NOW = datetime(2026, 11, 28, 15, 0, tzinfo=timezone.utc)


def test_demo_payloads_fill_the_mail_widgets():
    # Act
    payloads = demo_payloads(NOW)
    # Assert
    assert set(payloads) == {"mails.resumen", "mails.contador"}
    assert payloads["mails.resumen"]["value"] == len(payloads["mails.resumen"]["items"]) > 0


def test_demo_access_mail_shows_no_code():
    cards = demo_payloads(NOW)["mails.resumen"]["items"]
    access = [c for c in cards if c["category"] == "acceso"]
    assert access and all(c["subject"].startswith("Llegó un acceso de") for c in access)
    assert not any(ch.isdigit() for c in access for ch in c["subject"])


def test_demo_cards_are_newest_first():
    received = [c["received"] for c in demo_payloads(NOW)["mails.resumen"]["items"]]
    assert received == sorted(received, reverse=True)


def test_demo_default_look_has_no_ai_labels_except_access():
    # Arrange / Act
    payloads = demo_payloads(NOW)
    # Assert
    categories = {c["category"] for c in payloads["mails.resumen"]["items"]}
    assert categories == {"mail", "acceso"}
    assert [i["label"] for i in payloads["mails.contador"]["items"]] == ["No leídos", "Accesos"]


def test_demo_claude_look_keeps_the_labels():
    payloads = demo_payloads(NOW, mode="claude")
    assert "empresa" in {c["category"] for c in payloads["mails.resumen"]["items"]}
