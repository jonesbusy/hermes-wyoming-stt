"""Envelope-returning file transcription and a provider-like wrapper (no Hermes imports)."""

from __future__ import annotations

import asyncio
import os
import socket
from typing import Any

from .audio import read_wav_pcm16_mono16k, to_pcm16_mono16k
from .client import parse_uri, transcribe_pcm

DEFAULT_URI = "tcp://127.0.0.1:10300"
DEFAULT_TIMEOUT = 30.0


def resolve_uri(uri: str | None = None) -> str:
    return uri or os.environ.get("WYOMING_STT_URI") or DEFAULT_URI


def resolve_timeout(timeout: float | None = None) -> float:
    if timeout is not None:
        return float(timeout)
    try:
        return float(os.environ.get("WYOMING_STT_TIMEOUT") or DEFAULT_TIMEOUT)
    except ValueError:
        return DEFAULT_TIMEOUT


def _envelope(success: bool, transcript: str = "", error: str | None = None) -> dict[str, Any]:
    return {"success": success, "transcript": transcript, "provider": "wyoming", "error": error}


def transcribe_file(
    file_path: str | os.PathLike[str],
    *,
    uri: str | None = None,
    language: str | None = None,
    timeout: float | None = None,
) -> dict[str, Any]:
    """Transcribe an audio file; never raises, always returns the envelope dict."""
    try:
        path = os.fspath(file_path)
        if not os.path.isfile(path):
            return _envelope(False, error=f"audio file not found: {path}")
        if path.lower().endswith(".wav"):
            pcm = read_wav_pcm16_mono16k(path)
        else:
            pcm = to_pcm16_mono16k(path)
        text = asyncio.run(
            transcribe_pcm(
                resolve_uri(uri), pcm, language=language, timeout=resolve_timeout(timeout)
            )
        )
        return _envelope(True, transcript=text)
    except Exception as exc:
        return _envelope(False, error=str(exc) or type(exc).__name__)


def is_available(uri: str | None = None, timeout: float = 2.0) -> bool:
    """Quick TCP connect check."""
    try:
        host, port = parse_uri(resolve_uri(uri))
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception:
        return False


class WyomingSTTProvider:
    """Provider-shaped wrapper around transcribe_file."""

    name = "wyoming"
    display_name = "Wyoming (faster-whisper)"

    def __init__(self, uri: str | None = None, timeout: float | None = None) -> None:
        self.uri = uri
        self.timeout = timeout

    def is_available(self) -> bool:
        return is_available(self.uri)

    def transcribe(
        self,
        file_path: str | os.PathLike[str],
        *,
        model: str | None = None,
        language: str | None = None,
        **extra: Any,
    ) -> dict[str, Any]:
        """Transcribe a file. ``model`` and ``extra`` are ignored (server picks the model)."""
        return transcribe_file(file_path, uri=self.uri, language=language, timeout=self.timeout)
