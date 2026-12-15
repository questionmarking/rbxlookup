from datetime import datetime, timezone

import pytest

from rbxlookup import api


def make_fake(fail=()):
    def fake(url, payload=None):
        if any(part in url for part in fail):
            raise api.RobloxError("boom")
        if "usernames/users" in url:
            return {"data": [{"id": 42}]} if payload["usernames"] == ["Example_Player"] else {"data": []}
        if url.endswith("/v1/users/42"):
            return {
                "id": 42,
                "name": "Example_Player",
                "displayName": "Example",
                "description": "Hi",
                "created": "2012-03-04T05:06:07.89Z",
                "isBanned": False,
                "hasVerifiedBadge": True,
            }
        if "username-history" in url:
            return {"data": [{"name": "Old_Name"}]}
        if "friends/count" in url:
            return {"count": 12}
        if "followers/count" in url:
            return {"count": 3456}
        if "followings/count" in url:
            return {"count": 7}
        if "groups/roles" in url:
            return {"data": [{"group": {"name": "Club", "memberCount": 1500}, "role": {"name": "Member"}}]}
        raise AssertionError(url)

    return fake


def test_fetch_profile_maps_fields(monkeypatch):
    monkeypatch.setattr(api, "_request", make_fake())
    p = api.fetch_profile("Example_Player")
    assert (p.id, p.username, p.display_name) == (42, "Example_Player", "Example")
    assert (p.friends, p.followers, p.following) == (12, 3456, 7)
    assert p.verified and not p.banned
    assert p.groups[0].name == "Club" and p.groups[0].members == 1500
    assert p.past_usernames == ["Old_Name"]
    assert p.created.year == 2012


def test_unknown_user(monkeypatch):
    monkeypatch.setattr(api, "_request", make_fake())
    with pytest.raises(api.UserNotFound):
        api.fetch_profile("Ghost_User")


def test_invalid_username_makes_no_request(monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("no request expected")

    monkeypatch.setattr(api, "_request", boom)
    with pytest.raises(api.RobloxError):
        api.fetch_profile("no spaces!")


def test_optional_data_degrades_gracefully(monkeypatch):
    monkeypatch.setattr(api, "_request", make_fake(fail=("friends/count", "groups/roles")))
    p = api.fetch_profile("Example_Player")
    assert p.friends is None and p.groups == []
    assert p.followers == 3456


def test_parse_date_and_age():
    assert api.parse_date("2006-02-27T21:06:40.89Z").year == 2006
    assert api.parse_date("garbage") is None
    created = datetime(2020, 1, 1, tzinfo=timezone.utc)
    now = datetime(2021, 1, 2, tzinfo=timezone.utc)
    assert api.account_age(created, now) == "1 year, 2 days"
    assert api.account_age(None) == "unknown"
