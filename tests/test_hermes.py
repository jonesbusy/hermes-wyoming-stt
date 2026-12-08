"""Hermes plugin glue, tested against a stub of Hermes's TranscriptionProvider ABC."""

from __future__ import annotations

import abc
import sys
import types
from pathlib import Path

import pytest

import hermes_wyoming_stt
from hermes_wyoming_stt import hermes


class StubTranscriptionProvider(abc.ABC):
    @property
    @abc.abstractmethod
    def name(self) -> str: ...

    def is_available(self) -> bool:
        return True

    @abc.abstractmethod
    def transcribe(self, file_path, *, model=None, language=None, **extra): ...


@pytest.fixture
def hermes_stub(monkeypatch):
    """Fake ``agent.transcription_provider`` and ``hermes_cli.config`` modules."""
    config: dict = {}
    agent = types.ModuleType("agent")
    tp = types.ModuleType("agent.transcription_provider")
    tp.TranscriptionProvider = StubTranscriptionProvider
    cli = types.ModuleType("hermes_cli")
    cfg = types.ModuleType("hermes_cli.config")
    cfg.load_config = lambda: config
    for name, mod in {
        "agent": agent,
        "agent.transcription_provider": tp,
        "hermes_cli": cli,
        "hermes_cli.config": cfg,
    }.items():
        monkeypatch.setitem(sys.modules, name, mod)
    monkeypatch.delenv("WYOMING_STT_URI", raising=False)
    monkeypatch.delenv("WYOMING_STT_TIMEOUT", raising=False)
    return config


class FakeCtx:
    def __init__(self) -> None:
        self.providers: list = []

    def register_transcription_provider(self, provider) -> None:
        self.providers.append(provider)


def test_register_adds_wyoming_provider(hermes_stub):
    ctx = FakeCtx()
    hermes_wyoming_stt.register(ctx)
    [provider] = ctx.providers
    assert isinstance(provider, StubTranscriptionProvider)
    assert provider.name == "wyoming"


def test_is_available_makes_no_network_call(hermes_stub, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network call")

    monkeypatch.setattr("socket.create_connection", boom)
    assert hermes.make_provider().is_available() is True


def test_transcribe_uses_hermes_config(hermes_stub, fake_server, silence_wav):
    server = fake_server(transcript="salut")
    hermes_stub["stt"] = {"wyoming": {"uri": server.uri, "timeout": 5}}
    result = hermes.make_provider().transcribe(str(silence_wav), model="ignored", prompt="x")
    assert result == {"success": True, "transcript": "salut", "provider": "wyoming", "error": None}


def test_env_overrides_config_and_empty_language_is_dropped(
    hermes_stub, fake_server, silence_wav, monkeypatch
):
    server = fake_server()
    hermes_stub["stt"] = {"wyoming": {"uri": "tcp://127.0.0.1:1"}}
    monkeypatch.setenv("WYOMING_STT_URI", server.uri)
    result = hermes.make_provider().transcribe(str(silence_wav), language="")
    assert result["success"] is True
    assert server.events[0].type == "transcribe"
    assert not server.events[0].data.get("language")


def test_unreachable_server_returns_error_envelope(hermes_stub, closed_port_uri, silence_wav):
    hermes_stub["stt"] = {"wyoming": {"uri": closed_port_uri}}
    result = hermes.make_provider().transcribe(str(silence_wav))
    assert result["success"] is False
    assert result["provider"] == "wyoming"
    assert "cannot reach" in result["error"]


def test_settings_defaults_without_hermes(monkeypatch):
    monkeypatch.setitem(sys.modules, "hermes_cli", None)
    monkeypatch.delenv("WYOMING_STT_URI", raising=False)
    monkeypatch.delenv("WYOMING_STT_TIMEOUT", raising=False)
    assert hermes.resolve_settings() == ("tcp://127.0.0.1:10300", None)


def test_plugin_manifest_ships_with_package():
    manifest = Path(hermes_wyoming_stt.__file__).with_name("plugin.yaml").read_text()
    assert "name: wyoming-stt" in manifest
    assert "kind: backend" in manifest
