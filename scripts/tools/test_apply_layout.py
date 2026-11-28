from pathlib import Path

from apply_layout import layout_problems, merge_layout, resolve_placeholders, unresolved_placeholders

LAYOUT = {
    "pages": [{"id": "home", "title": "Inicio", "widgets": []}],
    "shortcuts": [{"id": "mic", "cmd": "%WINDIR%\\System32\\wscript.exe", "args": "{REPO}\\scripts\\audio\\toggle-mic.vbs"}],
    "rules": [{"id": "vscode-dev", "when": "app-in-front"}],
    "night": {"enabled": True, "start": "00:30", "end": "07:30"},
    "display": {"theme": "midnight", "accent": "#a78bfa", "appearance": {"style": "seamless"}},
}


def test_merge_layout_keeps_the_users_private_sections():
    # Arrange
    config = {"lan": {"token": "secret"}, "calendars": [{"name": "Mine", "url": "https://x/ics"}],
              "weather": {"city": "Here"}, "pages": [], "shortcuts": [], "rules": [], "display": {}}
    # Act
    result = merge_layout(config, LAYOUT)
    # Assert
    assert (result["lan"], result["calendars"], result["weather"]) == (config["lan"], config["calendars"], config["weather"])


def test_merge_layout_replaces_pages_shortcuts_rules_and_night():
    config = {"pages": [{"id": "old"}], "shortcuts": [{"id": "old"}], "rules": [], "night": {}, "display": {}}
    result = merge_layout(config, LAYOUT)
    assert [p["id"] for p in result["pages"]] == ["home"]
    assert [s["id"] for s in result["shortcuts"]] == ["mic"]
    assert result["night"]["start"] == "00:30"


def test_merge_layout_changes_only_the_look_in_display():
    config = {"display": {"language": "es", "pin": True, "theme": "default"}}
    result = merge_layout(config, LAYOUT)
    assert result["display"] == {"language": "es", "pin": True, "theme": "midnight", "accent": "#a78bfa",
                                 "appearance": {"style": "seamless"}}


def test_merge_layout_does_not_modify_the_original_config():
    config = {"pages": [{"id": "old"}], "display": {"theme": "default"}}
    merge_layout(config, LAYOUT)
    assert config == {"pages": [{"id": "old"}], "display": {"theme": "default"}}


def test_resolve_placeholders_fills_repo_and_environment_paths():
    # Arrange
    env = {"WINDIR": "C:\\Windows"}
    # Act
    result = resolve_placeholders(LAYOUT, Path("D:\\kit"), env)
    # Assert
    mic = result["shortcuts"][0]
    assert (mic["cmd"], mic["args"]) == ("C:\\Windows\\System32\\wscript.exe", "D:\\kit\\scripts\\audio\\toggle-mic.vbs")


def test_unresolved_placeholders_lists_values_the_user_still_has_to_fill_in():
    layout = {"shortcuts": [{"id": "lms", "cmd": "https://YOUR-LMS/my/"}, {"id": "ok", "cmd": "calc.exe"}]}
    assert unresolved_placeholders(layout) == ["shortcuts[0].cmd = https://YOUR-LMS/my/"]

def test_layout_problems_flags_a_result_without_pages():
    # Arrange
    merged = merge_layout({"display": {}}, {"pages": []})
    # Act
    problems = layout_problems(merged)
    # Assert
    assert problems == ["the result has no pages"]


def test_layout_problems_accepts_a_normal_result():
    assert layout_problems(merge_layout({"display": {}}, LAYOUT)) == []
