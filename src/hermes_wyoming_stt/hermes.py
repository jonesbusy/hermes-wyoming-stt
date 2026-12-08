"""Hermes plugin glue: registers ``WyomingSTTProvider`` as the ``wyoming`` STT provider.

Hermes modules are imported lazily, so the rest of the package works without Hermes.
"""

from __future__ import annotations

import os
from typing import Any

from .bridge import DEFAULT_URI, WyomingSTTProvider


def _hermes_stt_section() -> dict[str, Any]:
    """``stt.wyoming`` from the Hermes config, or {} when unavailable."""
    try:
        from hermes_cli.config import load_config

        section = (load_config().get("stt") or {}).get("wyoming") or {}
        return section if isinstance(section, dict) else {}
    except Exception:
        return {}


def resolve_settings() -> tuple[str, float | None]:
    """URI and timeout: env vars win over ``stt.wyoming.{uri,timeout}`` in the Hermes config."""
    section = _hermes_stt_section()
    uri = os.environ.get("WYOMING_STT_URI") or section.get("uri") or DEFAULT_URI
    timeout = os.environ.get("WYOMING_STT_TIMEOUT") or section.get("timeout")
    try:
        return str(uri), float(timeout) if timeout else None
    except (TypeError, ValueError):
        return str(uri), None


def make_provider() -> Any:
    """Build a provider instance that subclasses Hermes's ``TranscriptionProvider``."""
    from agent.transcription_provider import TranscriptionProvider

    class HermesWyomingSTTProvider(WyomingSTTProvider, TranscriptionProvider):
        name = "wyoming"
        display_name = "Wyoming (faster-whisper)"

        def is_available(self) -> bool:
            # Hermes forbids network calls here; server errors surface in the transcribe envelope.
            return True

        def transcribe(
            self,
            file_path: str | os.PathLike[str],
            *,
            model: str | None = None,
            language: str | None = None,
            **extra: Any,
        ) -> dict[str, Any]:
            self.uri, self.timeout = resolve_settings()
            return super().transcribe(file_path, model=model, language=language or None)

    return HermesWyomingSTTProvider()


def register(ctx: Any) -> None:
    ctx.register_transcription_provider(make_provider())
