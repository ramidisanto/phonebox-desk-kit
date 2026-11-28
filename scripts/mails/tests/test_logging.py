import logging

import main


def test_setup_logging_hides_oauth_library_info_lines(tmp_path, monkeypatch):
    # Arrange
    monkeypatch.setattr(main, "LOG_FILE", tmp_path / "mails.log")
    # Act
    main.setup_logging()
    # Assert
    assert logging.getLogger("google_auth_oauthlib").level >= logging.WARNING
