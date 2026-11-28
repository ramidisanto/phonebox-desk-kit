import main


def test_tracker_path_is_none_when_the_variable_is_not_set(monkeypatch):
    # Arrange
    monkeypatch.delenv("PHONEBOX_JOB_TRACKER", raising=False)
    # Act
    result = main.tracker_path()
    # Assert
    assert result is None


def test_tracker_path_reads_the_csv_location_from_the_environment(monkeypatch, tmp_path):
    # Arrange
    csv_path = tmp_path / "job_search_tracker.csv"
    monkeypatch.setenv("PHONEBOX_JOB_TRACKER", str(csv_path))
    # Act
    result = main.tracker_path()
    # Assert
    assert result == csv_path
