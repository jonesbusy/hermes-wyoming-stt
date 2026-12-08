"""Minimal async Wyoming ASR client."""

from __future__ import annotations

import asyncio
from urllib.parse import urlparse

from wyoming.asr import Transcribe, Transcript
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.client import AsyncTcpClient


class WyomingError(Exception):
    """Wyoming request failed."""


def parse_uri(uri: str) -> tuple[str, int]:
    """Parse ``tcp://host:port`` or ``host:port`` into (host, port)."""
    raw = uri.strip()
    if "://" not in raw:
        raw = "tcp://" + raw
    try:
        parsed = urlparse(raw)
        port = parsed.port
    except ValueError:
        raise WyomingError(f"invalid Wyoming URI: {uri!r}") from None
    if parsed.scheme != "tcp" or not parsed.hostname or port is None:
        raise WyomingError(f"invalid Wyoming URI (expected tcp://host:port): {uri!r}")
    return parsed.hostname, port


async def _run(host: str, port: int, pcm: bytes, language: str | None,
               rate: int, width: int, channels: int) -> str:
    client = AsyncTcpClient(host, port)
    await client.connect()
    try:
        await client.write_event(Transcribe(language=language).event())
        await client.write_event(AudioStart(rate=rate, width=width, channels=channels).event())
        step = rate * width * channels  # 1 second per chunk
        for i in range(0, len(pcm), step):
            chunk = AudioChunk(rate=rate, width=width, channels=channels, audio=pcm[i:i + step])
            await client.write_event(chunk.event())
        await client.write_event(AudioStop().event())
        while True:
            event = await client.read_event()
            if event is None:
                raise WyomingError("connection closed before transcript")
            if Transcript.is_type(event.type):
                return Transcript.from_event(event).text.strip()
    finally:
        try:
            await client.disconnect()
        except OSError:
            pass


async def transcribe_pcm(uri: str, pcm: bytes, *, language: str | None = None,
                         rate: int = 16000, width: int = 2, channels: int = 1,
                         timeout: float = 30.0) -> str:
    """Send PCM audio to a Wyoming ASR server and return the transcript text."""
    host, port = parse_uri(uri)
    try:
        return await asyncio.wait_for(
            _run(host, port, pcm, language, rate, width, channels), timeout=timeout)
    except WyomingError:
        raise
    except asyncio.TimeoutError:
        raise WyomingError(f"timeout after {timeout:g}s talking to {host}:{port}") from None
    except OSError as exc:
        raise WyomingError(f"cannot reach {host}:{port}: {exc.strerror or exc}") from None
    except Exception as exc:  # protocol errors etc.
        raise WyomingError(f"wyoming error: {type(exc).__name__}: {exc}") from None
