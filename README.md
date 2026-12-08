# hermes-wyoming-stt

A thin [Wyoming](https://github.com/OHF-Voice/wyoming) speech-to-text client: it sends an audio
file to a running Wyoming ASR server (e.g. faster-whisper) and returns the transcript.

## Status

- Not pushed; no remote yet.
- Not integrated with Hermes yet.

## Requirements

- Python >= 3.11
- A reachable Wyoming ASR server (default `tcp://127.0.0.1:10300`)
- `ffmpeg` on PATH for non-WAV input (OGG/Opus, MP3, ...) or WAVs that are not 16-bit mono 16 kHz

## Install

    python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'

## Usage

    .venv/bin/hermes-wyoming-stt check
    .venv/bin/hermes-wyoming-stt transcribe voice.ogg --language fr --timeout 30
    # {"success": true, "transcript": "...", "provider": "wyoming", "error": null}

`transcribe` exits 0 on success, 1 on failure. `check` exits 0 if the server is reachable.
`python -m hermes_wyoming_stt` works too.

## Configuration

- `WYOMING_STT_URI`: server URI (`tcp://host:port` or `host:port`), default `tcp://127.0.0.1:10300`
- `WYOMING_STT_TIMEOUT`: total request timeout in seconds, default `30`

Explicit arguments override environment variables.

## Python API

    from hermes_wyoming_stt.bridge import transcribe_file
    result = transcribe_file("voice.ogg", language="fr")  # never raises
    # {"success": bool, "transcript": str, "provider": "wyoming", "error": str | None}

## Development

    .venv/bin/python -m pytest -q
    WYOMING_STT_LIVE=1 .venv/bin/python -m pytest -q tests/test_live.py   # needs a live server
    .venv/bin/ruff check . && .venv/bin/ruff format --check .

## Roadmap

- Hermes plugin wrapping `WyomingSTTProvider` (deferred until the owner approves).

## License

MIT, pending owner confirmation.
