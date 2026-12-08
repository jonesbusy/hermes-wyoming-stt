import shutil

import pytest

from hermes_wyoming_stt.audio import AudioError, read_wav_pcm16_mono16k, to_pcm16_mono16k


def test_wav_fast_path(silence_wav):
    assert len(read_wav_pcm16_mono16k(silence_wav)) == 32000


def test_wav_conversion_with_ffmpeg(tmp_path, wav_file):
    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg not on PATH")
    path = wav_file(tmp_path / "stereo.wav", rate=44100, channels=2)
    pcm = read_wav_pcm16_mono16k(path)
    assert abs(len(pcm) - 32000) <= 64


def test_missing_file(tmp_path):
    with pytest.raises(AudioError):
        read_wav_pcm16_mono16k(tmp_path / "nope.wav")
    with pytest.raises(AudioError):
        to_pcm16_mono16k(tmp_path / "nope.ogg")
