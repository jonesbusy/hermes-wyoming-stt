import os

import pytest

from hermes_wyoming_stt.bridge import transcribe_file

pytestmark = pytest.mark.skipif(os.environ.get("WYOMING_STT_LIVE") != "1",
                                reason="set WYOMING_STT_LIVE=1 to run against a live server")


def test_live_silence(silence_wav):
    result = transcribe_file(silence_wav, uri="tcp://127.0.0.1:10300", language="fr", timeout=60)
    assert result["success"] is True, result["error"]
