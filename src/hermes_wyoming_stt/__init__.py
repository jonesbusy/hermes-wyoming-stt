"""Wyoming speech-to-text client bridge and Hermes STT plugin."""

__version__ = "0.1.0"


def register(ctx):
    """Hermes plugin entry point."""
    from .hermes import register as _register

    _register(ctx)
