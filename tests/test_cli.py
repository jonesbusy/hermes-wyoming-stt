import json

from hermes_wyoming_stt.cli import main


def test_transcribe_ok(fake_server, silence_wav, capsys):
    code = main(["transcribe", str(silence_wav), "--uri", fake_server().uri])
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["success"] is True and out["transcript"] == "bonjour le monde"


def test_transcribe_fail(silence_wav, closed_port_uri, capsys):
    code = main(["transcribe", str(silence_wav), "--uri", closed_port_uri, "--timeout", "5"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1 and out["success"] is False


def test_check(fake_server, closed_port_uri, capsys):
    uri = fake_server().uri
    main(["check", "--uri", uri])
    assert json.loads(capsys.readouterr().out) == {"available": True, "uri": uri}
    main(["check", "--uri", closed_port_uri])
    assert json.loads(capsys.readouterr().out)["available"] is False
