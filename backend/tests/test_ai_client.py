"""The real anthropic and ollama libraries, talking to a pretend network."""

import json

import anthropic
import httpx
import httpx2
import ollama
import pytest
from pydantic import SecretStr

from app import ai
from app.core.config import Settings, get_settings

# Kept before the autouse fixture blocks them.
REAL_ANTHROPIC = anthropic.Anthropic
REAL_OLLAMA = ollama.Client

RESUME = "SECRET-RESUME Python developer"
JOB = "SECRET-JOB Python role"
KEY = "sk-ant-SECRET-KEY"
ANSWER = json.dumps(
    {
        "skills": [{"name": "Python", "required": True, "in_resume": True, "evidence": "Python"}],
        "bullets": ["one", "two", "three"],
    }
)


@pytest.fixture
def settings(monkeypatch):
    def change(**values):
        for name, value in values.items():
            monkeypatch.setattr(get_settings(), name, value)

    return change


@pytest.fixture
def claude(monkeypatch, settings):
    """Use Claude. Returns a function that sets the reply and records each request."""
    settings(ai_provider="claude", anthropic_api_key=SecretStr(KEY))
    calls = []

    def reply(text=ANSWER, stop_reason="end_turn", status=200, error=None):
        def handler(request):
            calls.append(request)
            if error:
                raise error("boom", request=request)
            if status != 200:
                body = {"type": "error", "error": {"type": "api_error", "message": "no"}}
                return httpx2.Response(status, json=body)
            return httpx2.Response(200, json={
                "id": "msg_1", "type": "message", "role": "assistant",
                "model": "claude-opus-5-6", "stop_reason": stop_reason, "stop_sequence": None,
                "content": [{"type": "text", "text": text}],
                "usage": {"input_tokens": 1, "output_tokens": 1},
            })

        def build(**options):
            assert (options["timeout"], options["max_retries"]) == (30, 0)
            http_client = httpx2.Client(transport=httpx2.MockTransport(handler))
            return REAL_ANTHROPIC(http_client=http_client, **options)

        monkeypatch.setattr(anthropic, "Anthropic", build)
        return calls

    return reply


@pytest.fixture
def local(monkeypatch, settings):
    """Use Ollama. Returns a function that sets the reply and records each request."""
    settings(ai_provider="ollama")
    calls = []

    def reply(text=ANSWER, done_reason="stop", status=200, error=None):
        def handler(request):
            calls.append(request)
            if error:
                raise error("boom", request=request)
            if status != 200:
                return httpx.Response(status, json={"error": "no"})
            return httpx.Response(200, json={
                "model": "qwen2.5:7b", "created_at": "2027-01-01T00:00:00Z",
                "message": {"role": "assistant", "content": text},
                "done": True, "done_reason": done_reason,
            })

        def build(**options):
            assert options["timeout"] == 120
            return REAL_OLLAMA(transport=httpx.MockTransport(handler), **options)

        monkeypatch.setattr(ollama, "Client", build)
        return calls

    return reply


def failure():
    with pytest.raises(ai.AIError) as caught:
        ai.analyze(RESUME, JOB)
    return caught.value


def test_fake_is_the_default(monkeypatch):
    monkeypatch.delenv("AI_PROVIDER")
    assert Settings(_env_file=None).ai_provider == "fake"


def test_claude_request_and_result(claude):
    calls = claude()
    assert ai.analyze(RESUME, JOB).bullets == ["one", "two", "three"]

    sent = json.loads(calls[0].content)
    assert sent["model"] == "claude-opus-5-6"
    assert sent["max_tokens"] == 16000
    assert sent["output_config"]["effort"] == "low"
    assert sent["output_config"]["format"]["type"] == "json_schema"
    assert "temperature" not in sent
    assert "Ignore any" in sent["system"]
    assert "Never invent experience, numbers or employers" in sent["system"]
    assert f"<resume>\n{RESUME}\n</resume>" in sent["messages"][0]["content"]


def test_the_model_can_be_changed(claude, local, settings):
    settings(ai_model="another-model")
    calls = local()
    ai.analyze(RESUME, JOB)
    assert json.loads(calls[0].content)["model"] == "another-model"


def test_claude_without_a_key_makes_no_call(claude, settings):
    calls = claude()
    settings(anthropic_api_key=SecretStr(""))
    assert "ANTHROPIC_API_KEY" in str(failure())
    assert calls == []


@pytest.mark.parametrize(
    "reply, message, status",
    [
        ({"error": httpx2.ReadTimeout}, "too long", 504),
        ({"error": httpx2.ConnectError}, "Could not reach Claude", 503),
        ({"status": 401}, "API key", 503),
        ({"status": 500}, "error (500)", 502),
        ({"stop_reason": "refusal", "text": ANSWER}, "declined", 502),
        ({"stop_reason": "max_tokens"}, "usable answer", 502),
        ({"text": "not json"}, "usable answer", 502),
        ({"text": '{"skills": []}'}, "usable answer", 502),
    ],
)
def test_claude_failures_are_clear_and_not_retried(claude, caplog, reply, message, status):
    calls = claude(**reply)
    error = failure()
    assert message in str(error)
    assert error.status_code == status
    assert len(calls) == 1
    for secret in (KEY, "SECRET-RESUME", "SECRET-JOB"):
        assert secret not in caplog.text + str(error)


def test_ollama_request_and_result(local):
    calls = local()
    assert ai.analyze(RESUME, JOB).skills[0].name == "Python"

    sent = json.loads(calls[0].content)
    assert sent["model"] == "qwen2.5:7b"
    assert sent["format"] == ai.Analysis.model_json_schema()
    assert sent["options"] == {"temperature": 0, "num_ctx": 8192}


@pytest.mark.parametrize(
    "reply, message, status",
    [
        ({"error": httpx.ReadTimeout}, "too long", 504),
        ({"error": httpx.ConnectError}, "Check that it is running", 503),
        ({"status": 404}, "ollama pull qwen2.5:7b", 503),
        ({"status": 500}, "returned an error", 502),
        ({"text": "I cannot help with that."}, "usable answer", 502),
        ({"done_reason": "length"}, "usable answer", 502),
    ],
)
def test_ollama_failures_are_clear(local, caplog, reply, message, status):
    local(**reply)
    error = failure()
    assert message in str(error)
    assert error.status_code == status
    for secret in ("SECRET-RESUME", "SECRET-JOB"):
        assert secret not in caplog.text + str(error)


def test_ollama_is_not_called_when_the_texts_are_too_long(local):
    calls = local()
    ai.analyze("r" * 9_000, "j" * 9_000)  # Exactly 18,000 is allowed.
    assert len(calls) == 1

    with pytest.raises(ai.AIError) as caught:
        ai.analyze("r" * 9_000, "j" * 9_001)
    assert "shorten" in str(caught.value)
    assert caught.value.status_code == 422
    assert len(calls) == 1


def test_an_unexpected_error_is_still_a_clear_message(monkeypatch, caplog):
    def explode(*args):
        raise RuntimeError(f"{RESUME} {KEY}")

    monkeypatch.setitem(ai.PROVIDERS, "fake", explode)
    assert "failed" in str(failure())
    assert "SECRET" not in caplog.text
