"""Fake Wyoming ASR server for tests."""

from __future__ import annotations

import asyncio
import threading
import wave
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from wyoming.asr import Transcript
from wyoming.audio import AudioStop
from wyoming.event import Event, async_read_event, async_write_event
from wyoming.info import Info


@dataclass
class FakeServer:
    """Runs in a background thread with its own event loop.

    mode: "ok" | "info_first" | "close" | "slow"
    """

    transcript: str = "bonjour le monde"
    mode: str = "ok"
    delay: float = 5.0
    events: list[Event] = field(default_factory=list)
    port: int = 0

    @property
    def uri(self) -> str:
        return f"tcp://127.0.0.1:{self.port}"

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            while True:
                event = await async_read_event(reader)
                if event is None:
                    return
                self.events.append(event)
                if AudioStop.is_type(event.type):
                    break
            if self.mode == "close":
                return
            if self.mode == "slow":
                await asyncio.sleep(self.delay)
            if self.mode == "info_first":
                await async_write_event(Info().event(), writer)
            await async_write_event(Transcript(text=f"  {self.transcript} ").event(), writer)
        finally:
            writer.close()

    def start(self) -> None:
        self._loop = asyncio.new_event_loop()
        ready = threading.Event()

        async def serve() -> None:
            self._server = await asyncio.start_server(self._handle, "127.0.0.1", 0)
            self.port = self._server.sockets[0].getsockname()[1]
            ready.set()

        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._thread.start()
        asyncio.run_coroutine_threadsafe(serve(), self._loop)
        ready.wait(5)

    def stop(self) -> None:
        async def shutdown() -> None:
            self._server.close()
            tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

        asyncio.run_coroutine_threadsafe(shutdown(), self._loop).result(5)
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(5)
        self._loop.close()


@pytest.fixture
def fake_server():
    """Factory: fake_server(mode=..., transcript=...) -> started FakeServer."""
    servers: list[FakeServer] = []

    def make(**kwargs) -> FakeServer:
        server = FakeServer(**kwargs)
        server.start()
        servers.append(server)
        return server

    yield make
    for server in servers:
        server.stop()


@pytest.fixture
def closed_port_uri() -> str:
    import socket

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    return f"tcp://127.0.0.1:{port}"


def write_wav(path: Path, *, rate: int = 16000, channels: int = 1, seconds: float = 1.0) -> Path:
    frames = int(rate * seconds)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(b"\x00\x00" * frames * channels)
    return path


@pytest.fixture
def wav_file():
    """Factory: wav_file(path, rate=..., channels=..., seconds=...) -> silent PCM16 WAV path."""
    return write_wav


@pytest.fixture
def silence_wav(tmp_path: Path) -> Path:
    return write_wav(tmp_path / "silence.wav")
