import json

from rbxlookup import api
from rbxlookup.cli import main


def test_json_output(monkeypatch, capsys, profile):
    monkeypatch.setattr(api, "fetch_profile", lambda name: profile)
    assert main(["--json", "Example_Player"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["id"] == 42 and data["friends"] == 12


def test_unknown_user_returns_error(monkeypatch):
    def missing(name):
        raise api.UserNotFound("nope")

    monkeypatch.setattr(api, "fetch_profile", missing)
    assert main(["--no-banner", "Ghost_User"]) == 1


def test_pretty_output(monkeypatch, capsys, profile):
    monkeypatch.setattr(api, "fetch_profile", lambda name: profile)
    assert main(["Example_Player"]) == 0
    assert "FRIENDS" in capsys.readouterr().out


def test_no_username_outside_a_terminal():
    assert main(["--no-banner"]) == 2
