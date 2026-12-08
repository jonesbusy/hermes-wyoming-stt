import asyncio

import pytest
from wyoming.asr import Transcribe
from wyoming.audio import AudioChunk, AudioStart, AudioStop

from hermes_wyoming_stt.client import WyomingError, transcribe_pcm

PCM = bytes(range(256)) * 300  # 76800 bytes -> 3 chunks


def run(uri, **kw):
    return asyncio.run(transcribe_pcm(uri, PCM, **kw))


def test_event_sequence(fake_server):
    server = fake_server()
    assert run(server.uri, language="fr") == "bonjour le monde"
    ev = server.events
    assert Transcribe.is_type(ev[0].type) and ev[0].data["language"] == "fr"
    assert AudioStart.is_type(ev[1].type)
    assert (ev[1].data["rate"], ev[1].data["width"], ev[1].data["channels"]) == (16000, 2, 1)
    chunks = ev[2:-1]
    assert chunks and all(AudioChunk.is_type(e.type) for e in chunks)
    assert b"".join(e.payload for e in chunks) == PCM
    assert AudioStop.is_type(ev[-1].type)


def test_host_port_uri(fake_server):
    server = fake_server(transcript="salut")
    assert run(f"127.0.0.1:{server.port}") == "salut"


def test_info_then_transcript(fake_server):
    assert run(fake_server(mode="info_first").uri) == "bonjour le monde"


def test_closed_without_transcript(fake_server):
    with pytest.raises(WyomingError, match="closed"):
        run(fake_server(mode="close").uri)


def test_timeout(fake_server):
    with pytest.raises(WyomingError, match="timeout"):
        run(fake_server(mode="slow", delay=3).uri, timeout=0.5)


def test_unreachable(closed_port_uri):
    with pytest.raises(WyomingError):
        run(closed_port_uri, timeout=5)


@pytest.mark.parametrize("uri", ["", "tcp://host", "http://h:1", "tcp://h:notaport"])
def test_bad_uri(uri):
    with pytest.raises(WyomingError):
        run(uri)
