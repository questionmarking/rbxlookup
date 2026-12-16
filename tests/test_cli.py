import json

from rbxlookup import api, ui
from rbxlookup.cli import main


def test_json_output(monkeypatch, capsys, profile):
    monkeypatch.setattr(api, "fetch_profile", lambda name, **kwargs: profile)
    assert main(["--json", "Example_Player"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["id"] == 42 and data["friends"] == 12 and data["rap"] == 2500


def test_unknown_user_returns_error(monkeypatch):
    def missing(name, **kwargs):
        raise api.UserNotFound("nope")

    monkeypatch.setattr(api, "fetch_profile", missing)
    assert main(["--no-banner", "Ghost_User"]) == 1


def test_pretty_output(monkeypatch, capsys, profile):
    monkeypatch.setattr(api, "fetch_profile", lambda name, **kwargs: profile)
    monkeypatch.setattr(ui, "can_show_avatar", lambda: False)
    assert main(["Example_Player"]) == 0
    assert "FRIENDS" in capsys.readouterr().out


def test_no_rap_flag_skips_inventory(monkeypatch, profile):
    calls = []

    def fake(name, **kwargs):
        calls.append(kwargs)
        return profile

    monkeypatch.setattr(api, "fetch_profile", fake)
    monkeypatch.setattr(ui, "can_show_avatar", lambda: False)
    main(["--no-banner", "--no-rap", "Example_Player"])
    assert calls == [{"with_inventory": False}]


def test_no_avatar_flag_skips_fetch(monkeypatch, profile):
    called = []
    monkeypatch.setattr(api, "fetch_profile", lambda name, **kwargs: profile)
    monkeypatch.setattr(ui, "can_show_avatar", lambda: True)
    monkeypatch.setattr(api, "fetch_avatar", lambda uid, **kw: called.append(uid) or None)
    main(["--no-banner", "--no-avatar", "Example_Player"])
    assert called == []


def test_avatar_is_fetched_when_available(monkeypatch, profile):
    called = []
    monkeypatch.setattr(api, "fetch_profile", lambda name, **kwargs: profile)
    monkeypatch.setattr(ui, "can_show_avatar", lambda: True)
    monkeypatch.setattr(api, "fetch_avatar", lambda uid, **kw: called.append(uid) or None)
    main(["--no-banner", "Example_Player"])
    assert called == [42]


def test_avatar_is_skipped_without_renderer(monkeypatch, profile):
    called = []
    monkeypatch.setattr(api, "fetch_profile", lambda name, **kwargs: profile)
    monkeypatch.setattr(ui, "can_show_avatar", lambda: False)
    monkeypatch.setattr(api, "fetch_avatar", lambda uid, **kw: called.append(uid) or None)
    main(["--no-banner", "Example_Player"])
    assert called == []


def test_no_username_outside_a_terminal():
    assert main(["--no-banner"]) == 2