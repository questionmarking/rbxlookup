import urllib.error
import urllib.request
from datetime import datetime, timezone

import pytest

from rbxlookup import api

ITEMS = [
    {"assetId": 1, "name": "Cool Hat", "recentAveragePrice": 1000},
    {"assetId": 1, "name": "Cool Hat", "recentAveragePrice": 1000},
    {"assetId": 2, "name": "Rare Gear", "recentAveragePrice": 500},
]


def make_fake(fail=(), private=False):
    def fake(url, payload=None):
        if private and "assets/collectibles" in url:
            raise api.RobloxError("hidden", 403)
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
            return {"data": [{"name": "Old_Name"}], "nextPageCursor": None}
        if "friends/count" in url:
            return {"count": 12}
        if "followers/count" in url:
            return {"count": 3456}
        if "followings/count" in url:
            return {"count": 7}
        if "groups/roles" in url:
            return {"data": [{"group": {"name": "Club", "memberCount": 1500}, "role": {"name": "Member"}}]}
        if "assets/collectibles" in url:
            return {"data": ITEMS, "nextPageCursor": None}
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


def test_rap_is_summed_over_copies(monkeypatch):
    monkeypatch.setattr(api, "_request", make_fake())
    p = api.fetch_profile("Example_Player")
    assert p.inventory == "public"
    assert p.rap == 2500 and p.limiteds == 3
    assert p.collectibles[0].name == "Cool Hat" and p.collectibles[0].copies == 2


def test_private_inventory(monkeypatch):
    monkeypatch.setattr(api, "_request", make_fake(private=True))
    p = api.fetch_profile("Example_Player")
    assert p.inventory == "private" and p.rap is None


def test_inventory_can_be_skipped(monkeypatch):
    monkeypatch.setattr(api, "_request", make_fake(fail=("assets/collectibles",)))
    p = api.fetch_profile("Example_Player", with_inventory=False)
    assert p.inventory == "skipped" and p.rap is None


def test_inventory_error_is_unavailable(monkeypatch):
    monkeypatch.setattr(api, "_request", make_fake(fail=("assets/collectibles",)))
    p = api.fetch_profile("Example_Player")
    assert p.inventory == "unavailable" and p.rap is None
    assert p.followers == 3456


def test_collectibles_pagination(monkeypatch):
    seen = []

    def fake(url, payload=None):
        seen.append(url)
        if "cursor=abc" in url:
            return {"data": [ITEMS[2]], "nextPageCursor": None}
        return {"data": ITEMS[:2], "nextPageCursor": "abc"}

    monkeypatch.setattr(api, "_request", fake)
    items, state = api.fetch_collectibles(42)
    assert state == "public" and len(seen) == 2
    assert sum(c.total for c in items) == 2500


def test_username_history_follows_cursors(monkeypatch):
    seen = []

    def fake(url, payload=None):
        seen.append(url)
        if "cursor=next" in url:
            return {"data": [{"name": "Older_Name"}], "nextPageCursor": None}
        return {"data": [{"name": "Recent_Name"}], "nextPageCursor": "next"}

    monkeypatch.setattr(api, "_request", fake)
    names = api.fetch_username_history(42)
    assert names == ["Recent_Name", "Older_Name"]
    assert len(seen) == 2


def test_username_history_stops_on_error(monkeypatch):
    def fake(url, payload=None):
        raise api.RobloxError("boom")

    monkeypatch.setattr(api, "_request", fake)
    assert api.fetch_username_history(42) == []


def test_fetch_avatar_returns_bytes(monkeypatch):
    class FakeResponse:
        def read(self):
            return b"\x89PNG data"

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(urllib.request, "urlopen", lambda req, **kw: FakeResponse())
    assert api.fetch_avatar(42) == b"\x89PNG data"


def test_fetch_avatar_returns_none_on_failure(monkeypatch):
    def boom(req, **kw):
        raise urllib.error.URLError("nope")

    monkeypatch.setattr(urllib.request, "urlopen", boom)
    assert api.fetch_avatar(42) is None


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