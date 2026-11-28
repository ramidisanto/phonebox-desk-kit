from mails.panel_list import gmail_url, mail_id_at, save_panel_list


def test_mail_id_at_returns_the_id_at_a_one_based_position(tmp_path):
    # Arrange
    path = tmp_path / "panel_list.json"
    save_panel_list(path, ["18c2f0a1b2c3d4e5", "18c2f0a1b2c3d4e6"])
    # Act
    result = mail_id_at(path, 2)
    # Assert
    assert result == "18c2f0a1b2c3d4e6"


def test_mail_id_at_returns_none_for_positions_outside_the_list(tmp_path):
    path = tmp_path / "panel_list.json"
    save_panel_list(path, ["18c2f0a1b2c3d4e5"])
    assert mail_id_at(path, 0) is None
    assert mail_id_at(path, 2) is None


def test_mail_id_at_returns_none_when_the_file_is_missing(tmp_path):
    assert mail_id_at(tmp_path / "missing.json", 1) is None


def test_mail_id_at_rejects_ids_that_are_not_gmail_hex_ids(tmp_path):
    # Arrange
    path = tmp_path / "panel_list.json"
    path.write_text('{"version": 1, "ids": ["javascript:alert(1)", "../../x"]}', encoding="utf-8")
    # Act / Assert
    assert mail_id_at(path, 1) is None
    assert mail_id_at(path, 2) is None


def test_mail_id_at_returns_none_for_a_corrupt_file(tmp_path):
    path = tmp_path / "panel_list.json"
    path.write_text("{not json", encoding="utf-8")
    assert mail_id_at(path, 1) is None


def test_gmail_url_points_to_the_mail_in_all_mail():
    assert gmail_url("18c2f0a1b2c3d4e5") == "https://mail.google.com/mail/u/0/#all/18c2f0a1b2c3d4e5"
