import json
from datetime import datetime, timedelta, timezone

from mails.models import Classification, Mail
from mails.state import StoredMail, backfill_received, load_state, merge, new_mails, prune, save_state

NOW = datetime(2026, 11, 27, 20, 0, tzinfo=timezone.utc)
MAIL = Mail("m1", "rrhh@globant.example", "Entrevista", "snippet text", True)


def stored(seen_at: datetime = NOW) -> StoredMail:
    return StoredMail("empresa", "Globant", None, "rrhh@globant.example", "Entrevista", seen_at.isoformat())


def test_load_state_returns_empty_when_file_missing(tmp_path):
    assert load_state(tmp_path / "state.json") == {}


def test_save_then_load_round_trips(tmp_path):
    path = tmp_path / "state.json"
    save_state(path, {"m1": stored()})
    assert load_state(path) == {"m1": stored()}


def test_load_state_backs_up_corrupt_file_and_returns_empty(tmp_path):
    path = tmp_path / "state.json"
    path.write_text("{broken", encoding="utf-8")
    assert load_state(path) == {}
    assert not path.exists()
    assert len(list(tmp_path.glob("state.corrupt-*.json"))) == 1


def test_new_mails_skips_already_classified():
    other = Mail("m2", "a@b.com", "Hola", "x", False)
    assert new_mails([MAIL, other], {"m1": stored()}) == [other]


def test_merge_adds_classified_mails_without_snippet():
    result = merge({}, [MAIL], {"m1": Classification("empresa", "Globant", None)}, NOW)
    assert result == {"m1": stored()}
    assert "snippet" not in str(result)


def test_merge_does_not_modify_the_original_state():
    original: dict[str, StoredMail] = {}
    merge(original, [MAIL], {"m1": Classification("empresa", "Globant", None)}, NOW)
    assert original == {}


def test_prune_drops_entries_older_than_30_days():
    state = {"old": stored(NOW - timedelta(days=31)), "new": stored(NOW - timedelta(days=2))}
    assert set(prune(state, NOW)) == {"new"}

def test_merge_does_not_store_subject_of_access_mails():
    # Arrange
    mail = Mail("x", "Google <no-reply@google.com>", "Your code is 483921", "", True)
    # Act
    result = merge({}, [mail], {"x": Classification("acceso", service="Google")}, NOW)
    # Assert
    assert result["x"].subject == ""

def test_merge_stores_when_the_mail_arrived():
    # Arrange
    mail = Mail("r", "rrhh@globant.example", "Entrevista", "", True, received_at="2026-11-27T22:00:00+00:00")
    # Act
    result = merge({}, [mail], {"r": Classification("empresa", "Globant")}, NOW)
    # Assert
    assert result["r"].received_at == "2026-11-27T22:00:00+00:00"


def test_load_state_reads_entries_saved_before_received_at_existed(tmp_path):
    # Arrange
    path = tmp_path / "state.json"
    old = {"category": "empresa", "company": None, "service": None, "sender": "a@b.com",
           "subject": "Hola", "seen_at": NOW.isoformat()}
    path.write_text(json.dumps({"version": 1, "mails": {"old": old}}), encoding="utf-8")
    # Act
    state = load_state(path)
    # Assert
    assert state["old"].received_at == ""

def test_backfill_received_fills_arrival_for_entries_saved_without_it():
    # Arrange
    state = {"a": stored(), "b": stored()}
    fetched = [Mail("a", "rrhh@globant.example", "Entrevista", "", True, received_at="2026-11-27T22:00:00+00:00")]
    # Act
    result = backfill_received(state, fetched)
    # Assert
    assert (result["a"].received_at, result["b"].received_at) == ("2026-11-27T22:00:00+00:00", "")
    assert state["a"].received_at == ""

def test_merge_treats_a_mail_whose_subject_carries_a_code_as_access():
    # Arrange: the classifier got it wrong
    mail = Mail("c", "Banco <no-reply@banco.example>", "Tu código de verificación es 483920", "", True)
    # Act
    result = merge({}, [mail], {"c": Classification("empresa", "Banco")}, NOW)
    # Assert
    assert (result["c"].category, result["c"].subject) == ("acceso", "")


def test_merge_keeps_subjects_whose_numbers_are_not_codes():
    mail = Mail("y", "LinkedIn <jobs@linkedin.com>", "Programa de Verano 2026-2027 en SMS", "", True)
    result = merge({}, [mail], {"y": Classification("oferta")}, NOW)
    assert (result["y"].category, result["y"].subject) == ("oferta", "Programa de Verano 2026-2027 en SMS")


import pytest

from mails.state import ACCESS_SUBJECT


@pytest.mark.parametrize("subject", [
    "123-456 es tu código", "Use 12345678 to continue", "PIN: 4821", "Reset your account", "Confirm your email",
    "Tu clave temporal", "Magic link for Notion", "Security alert", "Tu token de acceso", "Passwords changed",
    "Your codes", "Restablecé tu contraseña", "Verificá tu cuenta", "123 456",
])
def test_access_rule_catches_login_mails_without_ai(subject):
    assert ACCESS_SUBJECT.search(subject)


@pytest.mark.parametrize("subject", [
    "Entrevista técnica el jueves", "Resumen de noviembre 2026", "TP 3 - Redes publicado", "Factura 1234",
])
def test_access_rule_leaves_ordinary_subjects_alone(subject):
    assert not ACCESS_SUBJECT.search(subject)
