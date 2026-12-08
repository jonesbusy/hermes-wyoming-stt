"""Minimal async Wyoming ASR client (stdlib only, so it loads inside Hermes's own Python)."""

from __future__ import annotations

import asyncio
import json
from typing import Any
from urllib.parse import urlparse

PROTOCOL_VERSION = "1.5.4"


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


async def write_event(
    writer: asyncio.StreamWriter,
    type_: str,
    data: dict[str, Any] | None = None,
    payload: bytes = b"",
) -> None:
    """Header JSON line, then optional data JSON bytes, then optional payload bytes."""
    header: dict[str, Any] = {"type": type_, "version": PROTOCOL_VERSION}
    data_bytes = json.dumps(data, ensure_ascii=False).encode() if data else b""
    if data_bytes:
        header["data_length"] = len(data_bytes)
    if payload:
        header["payload_length"] = len(payload)
    writer.write(json.dumps(header, ensure_ascii=False).encode() + b"\n" + data_bytes + payload)
    await writer.drain()


async def read_event(reader: asyncio.StreamReader) -> tuple[str, dict[str, Any]] | None:
    """Return (type, data) of the next event, or None when the stream ends. Payload is skipped."""
    line = await reader.readline()
    if not line:
        return None
    header = json.loads(line)
    data = header.get("data") or {}
    if header.get("data_length"):
        data.update(json.loads(await reader.readexactly(header["data_length"])))
    if header.get("payload_length"):
        await reader.readexactly(header["payload_length"])
    return header["type"], data


async def _run(
    host: str, port: int, pcm: bytes, language: str | None, rate: int, width: int, channels: int
) -> str:
    reader, writer = await asyncio.open_connection(host, port)
    try:
        await write_event(writer, "transcribe", {"language": language} if language else None)
        fmt = {"rate": rate, "width": width, "channels": channels}
        await write_event(writer, "audio-start", fmt)
        step = rate * width * channels  # 1 second per chunk
        for i in range(0, len(pcm), step):
            await write_event(writer, "audio-chunk", fmt, pcm[i : i + step])
        await write_event(writer, "audio-stop")
        while True:
            event = await read_event(reader)
            if event is None:
                raise WyomingError("connection closed before transcript")
            if event[0] == "transcript":
                return str(event[1].get("text", "")).strip()
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except OSError:
            pass


async def transcribe_pcm(
    uri: str,
    pcm: bytes,
    *,
    language: str | None = None,
    rate: int = 16000,
    width: int = 2,
    channels: int = 1,
    timeout: float = 30.0,
) -> str:
    """Send PCM audio to a Wyoming ASR server and return the transcript text."""
    host, port = parse_uri(uri)
    try:
        return await asyncio.wait_for(
            _run(host, port, pcm, language, rate, width, channels), timeout=timeout
        )
    except WyomingError:
        raise
    except TimeoutError:
        raise WyomingError(f"timeout after {timeout:g}s talking to {host}:{port}") from None
    except OSError as exc:
        raise WyomingError(f"cannot reach {host}:{port}: {exc.strerror or exc}") from None
    except Exception as exc:  # protocol errors etc.
        raise WyomingError(f"wyoming error: {type(exc).__name__}: {exc}") from None
