import json

import main
from mails.models import Mail
from mails.panel import wait_for_panel
from mails.state import StoredMail

A = "18c2f0a1b2c3d4e5"
B = "18c2f0a1b2c3d4e6"


def test_wait_for_panel_returns_as_soon_as_probe_succeeds():
    # Arrange
    answers, sleeps = iter([False, True]), []
    # Act
    up = wait_for_panel(lambda: next(answers), timeout_sec=300, interval_sec=10, sleep=sleeps.append)
    # Assert
    assert up is True
    assert sleeps == [10]


def test_wait_for_panel_gives_up_after_timeout():
    # Arrange
    sleeps = []
    # Act
    up = wait_for_panel(lambda: False, timeout_sec=30, interval_sec=10, sleep=sleeps.append)
    # Assert
    assert up is False
    assert sleeps == [10, 10, 10]


def fake_run_environment(tmp_path, monkeypatch, mails):
    posts = []
    monkeypatch.setattr(main, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(main, "PANEL_LIST", tmp_path / "panel_list.json")
    monkeypatch.setattr(main, "get_service", lambda *a, **k: object())
    monkeypatch.setattr(main, "list_inbox", lambda service, days, limit: mails)
    monkeypatch.setattr(main, "post_json", lambda url, payload: posts.append((url, payload)) or True)
    monkeypatch.setattr(main, "wait_for_panel", lambda probe: True)

    def no_claude(*args, **kwargs):
        raise AssertionError("claude must not run in none mode")

    monkeypatch.setattr(main, "run_claude", no_claude)
    return posts


def test_none_mode_never_calls_claude(tmp_path, monkeypatch):
    # Arrange
    mails = [Mail(A, "Ana <ana@example.com>", "Hola", "", True), Mail(B, "Beto <b@example.com>", "Chau", "", True)]
    fake_run_environment(tmp_path, monkeypatch, mails)
    # Act
    code = main.run(dry_run=False, limit=10, allow_browser=False, mode="none")
    # Assert
    assert code == 0
    saved = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))["mails"]
    assert {entry["category"] for entry in saved.values()} == {"mail"}


def test_none_mode_notifies_new_unread_mails_only(tmp_path, monkeypatch):
    # Arrange
    old = StoredMail("mail", None, None, "x@example.com", "Vieja", "2026-11-28T10:00:00+00:00")
    main.save_state(tmp_path / "state.json", {"0000aaaa": old})  # not the first run
    mails = [Mail(A, "Ana <ana@example.com>", "Hola", "", True), Mail(B, "Beto <b@example.com>", "Leído", "", False)]
    posts = fake_run_environment(tmp_path, monkeypatch, mails)
    # Act
    main.run(dry_run=False, limit=10, allow_browser=False, mode="none")
    # Assert
    notes = [p for u, p in posts if u.endswith("/api/notify")]
    assert [n["text"] for n in notes] == ["Ana: Hola"]


def test_send_to_panel_saves_stable_slots_and_mode(tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setattr(main, "PANEL_LIST", tmp_path / "panel_list.json")
    monkeypatch.setattr(main, "post_json", lambda url, payload: True)
    state = {A: StoredMail("mail", None, None, "a@example.com", "x", "2026-11-28T10:00:00+00:00"),
             B: StoredMail("mail", None, None, "b@example.com", "y", "2026-11-28T11:00:00+00:00")}
    # Act
    main.send_to_panel(state, {A, B}, {}, {}, first_run=True, mode="none")
    # Assert
    saved = json.loads((tmp_path / "panel_list.json").read_text(encoding="utf-8"))
    assert (saved["version"], saved["mode"], saved["slots"]) == (2, "none", [B, A])


def test_send_to_panel_starts_a_new_list_revision_and_cards_carry_their_ref(tmp_path, monkeypatch):
    # Arrange
    posts = []
    monkeypatch.setattr(main, "PANEL_LIST", tmp_path / "panel_list.json")
    monkeypatch.setattr(main, "post_json", lambda url, payload: posts.append((url, payload)) or True)
    state = {A: StoredMail("mail", None, None, "a@example.com", "x", "2026-11-28T10:00:00+00:00")}
    # Act
    main.send_to_panel(state, {A}, {}, {}, first_run=True, mode="none")
    main.send_to_panel(state, {A}, {}, {}, first_run=True, mode="none")
    # Assert
    saved = json.loads((tmp_path / "panel_list.json").read_text(encoding="utf-8"))
    resumen = [p for u, p in posts if u.endswith("/api/push/mails.resumen")][-1]
    assert saved["rev"] == 2
    assert resumen["items"][0]["ref"] == 201
