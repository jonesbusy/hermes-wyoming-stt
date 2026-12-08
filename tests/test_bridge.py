from hermes_wyoming_stt.bridge import WyomingSTTProvider, transcribe_file

KEYS = {"success", "transcript", "provider", "error"}


def test_success(fake_server, silence_wav):
    result = transcribe_file(silence_wav, uri=fake_server().uri, language="fr")
    assert result == {
        "success": True,
        "transcript": "bonjour le monde",
        "provider": "wyoming",
        "error": None,
    }


def test_missing_file(tmp_path):
    missing = tmp_path / "missing.wav"
    result = transcribe_file(missing)
    assert set(result) == KEYS and result["success"] is False
    assert str(missing) in result["error"]


def test_unreachable(silence_wav, closed_port_uri):
    result = transcribe_file(silence_wav, uri=closed_port_uri, timeout=5)
    assert result["success"] is False and result["error"]


def test_env_uri(fake_server, silence_wav, monkeypatch):
    monkeypatch.setenv("WYOMING_STT_URI", fake_server(transcript="env ok").uri)
    assert transcribe_file(silence_wav)["transcript"] == "env ok"


def test_explicit_uri_wins(fake_server, silence_wav, monkeypatch, closed_port_uri):
    monkeypatch.setenv("WYOMING_STT_URI", closed_port_uri)
    assert transcribe_file(silence_wav, uri=fake_server().uri)["success"] is True


def test_provider(fake_server, silence_wav, closed_port_uri):
    assert WyomingSTTProvider.name == "wyoming"
    assert WyomingSTTProvider(uri=closed_port_uri).is_available() is False
    server = fake_server()
    provider = WyomingSTTProvider(uri=server.uri)
    assert provider.is_available() is True
    assert provider.transcribe(silence_wav, model="ignored")["success"] is True
