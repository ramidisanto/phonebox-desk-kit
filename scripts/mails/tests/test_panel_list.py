import json

from mails.panel_list import PanelList, gmail_url, load_panel_list, mail_id_at, save_panel_list, without

A = "18c2f0a1b2c3d4e5"
B = "18c2f0a1b2c3d4e6"


def test_save_and_load_round_trip(tmp_path):
    # Arrange
    path = tmp_path / "panel_list.json"
    panel = PanelList(slots=(A, None, B), unread=(A, B), mode="none")
    # Act
    save_panel_list(path, panel)
    # Assert
    assert load_panel_list(path) == panel
    assert json.loads(path.read_text(encoding="utf-8"))["version"] == 2


def test_load_reads_version_1_file(tmp_path):
    # Arrange
    path = tmp_path / "panel_list.json"
    path.write_text(json.dumps({"version": 1, "ids": [A, B]}), encoding="utf-8")
    # Act
    panel = load_panel_list(path)
    # Assert
    assert panel == PanelList(slots=(A, B), unread=(A, B), mode="none")


def test_load_returns_none_when_the_file_is_missing(tmp_path):
    assert load_panel_list(tmp_path / "missing.json") is None


def test_load_returns_none_for_a_corrupt_file(tmp_path):
    path = tmp_path / "panel_list.json"
    path.write_text("{not json", encoding="utf-8")
    assert load_panel_list(path) is None


def test_load_rejects_non_hex_id(tmp_path):
    # Arrange
    path = tmp_path / "panel_list.json"
    path.write_text(json.dumps({"version": 2, "slots": ["javascript:alert(1)"], "unread": [], "mode": "none"}),
                    encoding="utf-8")
    # Act / Assert
    assert load_panel_list(path) is None


def test_load_rejects_unknown_mode(tmp_path):
    path = tmp_path / "panel_list.json"
    path.write_text(json.dumps({"version": 2, "slots": [A], "unread": [A], "mode": "gpt"}), encoding="utf-8")
    assert load_panel_list(path) is None


def test_mail_id_at_returns_the_id_at_a_one_based_position():
    panel = PanelList(slots=(A, B), unread=(A, B), mode="none")
    assert mail_id_at(panel, 2) == B


def test_mail_id_at_returns_none_for_positions_outside_the_list():
    panel = PanelList(slots=(A,), unread=(A,), mode="none")
    assert mail_id_at(panel, 0) is None
    assert mail_id_at(panel, 2) is None


def test_mail_id_at_returns_none_for_empty_slot():
    panel = PanelList(slots=(None, B), unread=(B,), mode="none")
    assert mail_id_at(panel, 1) is None


def test_without_clears_slot_and_unread_and_keeps_other_positions():
    # Arrange
    panel = PanelList(slots=(A, B), unread=(A, B), mode="claude")
    # Act
    result = without(panel, 1)
    # Assert
    assert result == PanelList(slots=(None, B), unread=(B,), mode="claude")
    assert panel.slots == (A, B)


def test_gmail_url_points_to_the_mail_in_all_mail():
    assert gmail_url(A) == "https://mail.google.com/mail/u/0/#all/18c2f0a1b2c3d4e5"


from mails.panel_list import card_ref, mail_id_for, next_rev


def test_card_ref_joins_list_revision_and_position():
    assert card_ref(rev=7, position=3) == 703


def test_mail_id_for_accepts_a_ref_from_the_current_list():
    panel = PanelList(slots=(A, B), unread=(A, B), mode="none", rev=7)
    assert mail_id_for(panel, 702) == B


def test_mail_id_for_rejects_a_ref_from_an_older_list():
    panel = PanelList(slots=(A, B), unread=(A, B), mode="none", rev=8)
    assert mail_id_for(panel, 702) is None


def test_next_rev_counts_up_and_wraps_before_four_digits():
    assert next_rev(None) == 1
    assert next_rev(PanelList(slots=(), unread=(), mode="none", rev=41)) == 42
    assert next_rev(PanelList(slots=(), unread=(), mode="none", rev=999)) == 1


def test_save_and_load_keep_the_revision(tmp_path):
    path = tmp_path / "panel_list.json"
    save_panel_list(path, PanelList(slots=(A,), unread=(A,), mode="none", rev=12))
    assert load_panel_list(path).rev == 12


def test_save_survives_another_writer_in_between(tmp_path, monkeypatch):
    # Arrange: another process saves its list while this one is about to move its temp file into place
    import mails.panel_list as panel_list_module

    path = tmp_path / "panel_list.json"
    real_replace = panel_list_module.os.replace
    calls = []

    def replace_after_other_writer(src, dst):
        if not calls:
            calls.append(1)
            save_panel_list(path, PanelList(slots=(B,), unread=(B,), mode="none", rev=2))
        real_replace(src, dst)

    monkeypatch.setattr(panel_list_module.os, "replace", replace_after_other_writer)
    # Act
    save_panel_list(path, PanelList(slots=(A,), unread=(A,), mode="none", rev=1))
    # Assert
    assert load_panel_list(path).slots == (A,)
