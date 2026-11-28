import json

import main


def test_send_to_panel_keeps_the_card_list_only_when_the_push_worked(tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setattr(main, "PANEL_LIST", tmp_path / "panel_list.json")
    monkeypatch.setattr(main, "post_json", lambda url, payload: False)
    # Act
    main.send_to_panel({}, set(), {}, {}, first_run=True, mode="none")
    # Assert
    assert not (tmp_path / "panel_list.json").exists()
