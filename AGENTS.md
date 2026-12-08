# AGENTS.md

Python client that sends audio files to a Wyoming speech-to-text server and returns a transcript,
packaged as a Hermes STT plugin (`src/hermes_wyoming_stt/` is the plugin directory).
Usage and configuration: see [README.md](README.md).

## Commands

```sh
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'    # install
.venv/bin/python -m pytest -q                                   # unit tests
WYOMING_STT_LIVE=1 .venv/bin/python -m pytest -q tests/test_live.py  # live test, needs server
.venv/bin/hermes-wyoming-stt check                              # server reachability
.venv/bin/ruff check . && .venv/bin/ruff format --check .       # lint
```

## Hard rules

- Do not push without the owner's explicit approval.
- Runtime code stays stdlib-only: the plugin runs in Hermes's own (Nix) Python. `wyoming` is a
  dev dependency for the test fake server only.
- Import Hermes modules lazily (only in `hermes.py`), so the CLI works without Hermes.
- No secrets, tokens, or machine-local paths in committed files.
- Python >= 3.11.

## Hermes contract

`hermes.py` registers a `TranscriptionProvider` named `wyoming` that wraps
`bridge.WyomingSTTProvider`. The result envelope `{success, transcript, provider, error}` is
fixed and must not change. `is_available()` must not make network calls.
