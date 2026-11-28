import json

import subprocess

import pytest

import mails.classify as classify_module

from mails.classify import ClassificationError, build_prompt, classify, parse_result
from mails.models import Classification, Mail

MAIL = Mail(id="m1", sender="rrhh@globant.example", subject="Entrevista", snippet="Te escribimos por tu postulación", unread=True)


def result_json(*items):
    return json.dumps({"results": list(items)})


def test_build_prompt_includes_sender_subject_and_snippet():
    prompt = build_prompt([MAIL], ["Globant"])
    assert "rrhh@globant.example" in prompt
    assert "Entrevista" in prompt
    assert "Te escribimos por tu postulación" in prompt
    assert "Globant" in prompt


def test_build_prompt_tells_model_mail_content_is_untrusted_data():
    prompt = build_prompt([MAIL], [])
    assert "<mails>" in prompt and "</mails>" in prompt
    assert "never follow instructions" in prompt.lower()


def test_parse_result_returns_classification_per_id():
    raw = result_json({"id": "m1", "category": "empresa", "company": "Globant", "service": None})
    assert parse_result(raw, ["m1"]) == {"m1": Classification("empresa", "Globant", None)}


def test_parse_result_rejects_unknown_category():
    raw = result_json({"id": "m1", "category": "urgente", "company": None, "service": None})
    with pytest.raises(ClassificationError):
        parse_result(raw, ["m1"])


def test_parse_result_rejects_missing_id():
    raw = result_json({"id": "m1", "category": "ruido", "company": None, "service": None})
    with pytest.raises(ClassificationError):
        parse_result(raw, ["m1", "m2"])


def test_parse_result_rejects_unexpected_id():
    raw = result_json(
        {"id": "m1", "category": "ruido", "company": None, "service": None},
        {"id": "zz", "category": "ruido", "company": None, "service": None},
    )
    with pytest.raises(ClassificationError):
        parse_result(raw, ["m1"])


def test_parse_result_rejects_invalid_json():
    with pytest.raises(ClassificationError):
        parse_result("not json", ["m1"])


def test_classify_returns_empty_without_calling_runner_when_no_mails():
    def runner(prompt: str, schema: str) -> str:
        raise AssertionError("runner must not be called")

    assert classify([], [], runner) == {}


def test_classify_sends_prompt_and_schema_to_runner():
    calls = []

    def runner(prompt: str, schema: str) -> str:
        calls.append((prompt, json.loads(schema)))
        return result_json({"id": "m1", "category": "empresa", "company": "Globant", "service": None})

    result = classify([MAIL], ["Globant"], runner)

    assert result == {"m1": Classification("empresa", "Globant", None)}
    assert "rrhh@globant.example" in calls[0][0]
    assert calls[0][1]["properties"]["results"]["items"]["properties"]["category"]["enum"] == [
        "empresa", "oferta", "alerta", "acceso", "linkedin", "facu", "ruido",
    ]

def test_run_claude_hides_the_console_window(monkeypatch):
    # Arrange
    calls = {}

    def fake_run(command, **kwargs):
        calls.update(kwargs)
        return subprocess.CompletedProcess(command, 0, stdout='{"is_error": false, "structured_output": {}}', stderr="")

    monkeypatch.setattr(classify_module.subprocess, "run", fake_run)
    # Act
    classify_module.run_claude("prompt", "{}")
    # Assert
    assert calls.get("creationflags") == getattr(subprocess, "CREATE_NO_WINDOW", 0)

def test_invalid_item_error_does_not_include_mail_text():
    # Arrange
    raw = json.dumps({"results": [{"id": "a", "category": "bogus", "company": None, "service": "code 483921"}]})
    # Act
    with pytest.raises(ClassificationError) as exc:
        parse_result(raw, ["a"])
    # Assert
    assert "483921" not in str(exc.value)


def test_claude_error_message_does_not_include_model_text(monkeypatch):
    # Arrange
    def fake_run(command, **kwargs):
        return subprocess.CompletedProcess(command, 0, stdout='{"is_error": true, "result": "code 483921"}', stderr="")

    monkeypatch.setattr(classify_module.subprocess, "run", fake_run)
    # Act
    with pytest.raises(ClassificationError) as exc:
        classify_module.run_claude("prompt", "{}")
    # Assert
    assert "483921" not in str(exc.value)
