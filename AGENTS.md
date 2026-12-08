# AGENTS.md

Python client that sends audio files to a Wyoming speech-to-text server and returns a transcript.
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

- Do not push or add remotes without the owner's explicit approval.
- No Hermes integration (imports, `plugin.yaml`, `register()`) until the owner approves.
- No secrets, tokens, or machine-local paths in committed files.
- Python >= 3.11.

## Planned Hermes shape

A future Hermes plugin would wrap `bridge.WyomingSTTProvider`; the result envelope
`{success, transcript, provider, error}` is fixed and must not change.
