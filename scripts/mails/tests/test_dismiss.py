import json

import dismiss_mail
from fakes import FakeGmail
from mails.dismiss import dismiss_at
from mails.gmail_client import AuthRequired
from mails.panel_list import PanelList, load_panel_list, save_panel_list
from mails.state import StoredMail

A = "18c2f0a1b2c3d4e5"
B = "18c2f0a1b2c3d4e6"
STATE = {
    A: StoredMail("mail", None, None, "Ana <ana@example.com>", "Hola", "2026-11-28T10:00:00+00:00"),
    B: StoredMail("mail", None, None, "Beto <beto@example.com>", "Chau", "2026-11-28T09:00:00+00:00"),
}


class Panel:
    """Stands in for post_json: keeps every payload and answers with a fixed result."""

    def __init__(self, ok=True):
        self.ok = ok
        self.posts = []

    def __call__(self, url, payload):
        self.posts.append((url, payload))
        return self.ok


def saved_list(tmp_path):
    path = tmp_path / "panel_list.json"
    save_panel_list(path, PanelList(slots=(A, B), unread=(A, B), mode="none"))
    return path


def test_dismiss_marks_read_and_pushes_without_that_card(tmp_path):
    # Arrange
    path, service, panel = saved_list(tmp_path), FakeGmail(), Panel()
    # Act
    done = dismiss_at(1, path, STATE, service, panel)
    # Assert
    assert done == "done"
    assert [m[1] for m in service.modified] == [A]
    resumen = next(p for u, p in panel.posts if u.endswith("/api/push/mails.resumen"))
    assert [i["pos"] for i in resumen["items"]] == [2]
    assert load_panel_list(path).slots == (None, B)


def test_dismiss_updates_the_counter(tmp_path):
    # Arrange
    path, panel = saved_list(tmp_path), Panel()
    # Act
    dismiss_at(2, path, STATE, FakeGmail(), panel)
    # Assert
    contador = next(p for u, p in panel.posts if u.endswith("/api/push/mails.contador"))
    assert contador["value"] == 1


def test_dismiss_twice_marks_only_once(tmp_path):
    # Arrange
    path, service = saved_list(tmp_path), FakeGmail()
    # Act
    first = dismiss_at(1, path, STATE, service, Panel())
    second = dismiss_at(1, path, STATE, service, Panel())
    # Assert
    assert (first, second) == ("done", "empty")
    assert len(service.modified) == 1


def test_dismiss_keeps_list_when_push_fails(tmp_path):
    # Arrange
    path, service = saved_list(tmp_path), FakeGmail()
    before = path.read_text(encoding="utf-8")
    # Act
    dismiss_at(1, path, STATE, service, Panel(ok=False))
    # Assert
    assert path.read_text(encoding="utf-8") == before
    assert len(service.modified) == 1


def test_dismiss_unknown_position_does_not_touch_gmail(tmp_path):
    # Arrange
    path, service = saved_list(tmp_path), FakeGmail()
    # Act
    done = dismiss_at(9, path, STATE, service, Panel())
    # Assert
    assert done == "empty"
    assert service.modified == []


def test_run_asks_to_sign_in_again_when_gmail_needs_auth(tmp_path, monkeypatch):
    # Arrange
    panel = Panel()
    monkeypatch.setattr(dismiss_mail, "PANEL_LIST", saved_list(tmp_path))
    monkeypatch.setattr(dismiss_mail, "post_json", panel)

    def needs_auth(*args, **kwargs):
        raise AuthRequired("expired")

    monkeypatch.setattr(dismiss_mail, "get_service", needs_auth)
    # Act
    code = dismiss_mail.run(1, open_first=False)
    # Assert
    assert code == 1
    assert "volver a iniciar sesión" in json.dumps(panel.posts, ensure_ascii=False)


def test_run_reports_a_gmail_failure_without_its_details(tmp_path, monkeypatch):
    # Arrange
    panel = Panel()
    monkeypatch.setattr(dismiss_mail, "PANEL_LIST", saved_list(tmp_path))
    monkeypatch.setattr(dismiss_mail, "post_json", panel)
    monkeypatch.setattr(dismiss_mail, "load_state", lambda path: STATE)

    class Broken(FakeGmail):
        def execute(self):
            raise OSError("secret detail from the server")

    monkeypatch.setattr(dismiss_mail, "get_service", lambda *a, **k: Broken())
    # Act
    code = dismiss_mail.run(1, open_first=False)
    # Assert
    assert code == 1
    sent = json.dumps(panel.posts, ensure_ascii=False)
    assert "No pude marcarlo como leído" in sent
    assert "secret detail" not in sent


def test_dismiss_ignores_a_card_from_an_older_list(tmp_path):
    # Arrange: the phone still shows revision 3 while the PC already saved revision 4
    path, service = tmp_path / "panel_list.json", FakeGmail()
    save_panel_list(path, PanelList(slots=(A, B), unread=(A, B), mode="none", rev=4))
    # Act
    result = dismiss_at(301, path, STATE, service, Panel())
    # Assert
    assert result == "stale"
    assert service.modified == []


def test_run_tells_the_user_the_list_changed(tmp_path, monkeypatch):
    # Arrange
    panel, path = Panel(), tmp_path / "panel_list.json"
    save_panel_list(path, PanelList(slots=(A, B), unread=(A, B), mode="none", rev=4))
    monkeypatch.setattr(dismiss_mail, "PANEL_LIST", path)
    monkeypatch.setattr(dismiss_mail, "post_json", panel)
    monkeypatch.setattr(dismiss_mail, "load_state", lambda p: STATE)
    monkeypatch.setattr(dismiss_mail, "get_service", lambda *a, **k: FakeGmail())
    # Act
    code = dismiss_mail.run(301, open_first=False)
    # Assert
    assert code == 1
    assert "La lista cambió" in json.dumps(panel.posts, ensure_ascii=False)
