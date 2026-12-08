"""Load audio files as raw 16-bit mono 16 kHz PCM."""

from __future__ import annotations

import os
import shutil
import subprocess
import wave

FFMPEG_TIMEOUT = 120.0


class AudioError(Exception):
    """Audio could not be read or converted."""


def to_pcm16_mono16k(path: str | os.PathLike[str]) -> bytes:
    """Convert any audio file to s16le mono 16 kHz PCM with ffmpeg."""
    path = os.fspath(path)
    if not os.path.isfile(path):
        raise AudioError(f"audio file not found: {path}")
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise AudioError("ffmpeg not found on PATH")
    cmd = [
        ffmpeg,
        "-nostdin",
        "-loglevel",
        "error",
        "-i",
        path,
        "-f",
        "s16le",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=FFMPEG_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise AudioError("ffmpeg timed out") from None
    except OSError as exc:
        raise AudioError(f"ffmpeg could not run: {exc}") from None
    if proc.returncode != 0:
        msg = proc.stderr.decode(errors="replace").strip().splitlines()
        raise AudioError(f"ffmpeg failed: {msg[-1] if msg else proc.returncode}")
    return proc.stdout


def read_wav_pcm16_mono16k(path: str | os.PathLike[str]) -> bytes:
    """Read a WAV file; convert with ffmpeg unless already 16-bit mono 16 kHz."""
    path = os.fspath(path)
    if not os.path.isfile(path):
        raise AudioError(f"audio file not found: {path}")
    try:
        with wave.open(path, "rb") as wav:
            if (wav.getsampwidth(), wav.getnchannels(), wav.getframerate()) == (2, 1, 16000):
                return wav.readframes(wav.getnframes())
    except (wave.Error, EOFError):
        pass  # unsupported WAV variant (e.g. float): let ffmpeg handle it
    return to_pcm16_mono16k(path)
