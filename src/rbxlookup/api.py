"""Thin client for Roblox's public web APIs (no login, no API key)."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Optional

USER_AGENT = "rbxlookup/0.3 (+https://github.com/questionmarking/rbxlookup)"
TIMEOUT = 10
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")


class RobloxError(Exception):
    """Something went wrong while talking to Roblox."""

    def __init__(self, message: str = "", status: Optional[int] = None):
        super().__init__(message)
        self.status = status


class UserNotFound(RobloxError):
    """No Roblox account matches the username."""


@dataclass
class Group:
    name: str
    role: str
    members: int


@dataclass
class Collectible:
    """A limited item, possibly owned in several copies."""

    name: str
    rap: int
    copies: int = 1

    @property
    def total(self) -> int:
        return self.rap * self.copies


@dataclass
class Profile:
    id: int
    username: str
    display_name: str
    description: str
    created: Optional[datetime]
    banned: bool = False
    verified: bool = False
    friends: Optional[int] = None
    followers: Optional[int] = None
    following: Optional[int] = None
    groups: list = field(default_factory=list)
    past_usernames: list = field(default_factory=list)
    # Inventory: "public", "partial", "private", "unavailable" or "skipped"
    inventory: str = "skipped"
    rap: Optional[int] = None
    limiteds: Optional[int] = None
    collectibles: list = field(default_factory=list)

    @property
    def url(self) -> str:
        return f"https://www.roblox.com/users/{self.id}/profile"

    def to_dict(self) -> dict:
        data = asdict(self)
        data["created"] = self.created.isoformat() if self.created else None
        data["url"] = self.url
        return data


def _request(url: str, payload: Optional[dict] = None):
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=body, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise RobloxError("Roblox is rate limiting requests, try again in a minute.", 429) from exc
        raise RobloxError(f"Roblox answered with HTTP {exc.code}.", exc.code) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RobloxError("Could not reach Roblox. Check your internet connection.") from exc
    except ValueError as exc:
        raise RobloxError("Roblox sent a response that could not be read.") from exc


def _try(url: str):
    """Like _request, but optional data simply comes back as None on failure."""
    try:
        return _request(url)
    except RobloxError:
        return None


def parse_date(value) -> Optional[datetime]:
    if not value:
        return None
    cleaned = re.sub(r"\.\d+", "", str(value)).replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(cleaned)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def account_age(created: Optional[datetime], now: Optional[datetime] = None) -> str:
    if created is None:
        return "unknown"
    now = now or datetime.now(timezone.utc)
    days = max((now - created).days, 0)
    years, rest = divmod(days, 365)
    day_part = f"{rest} day{'s' if rest != 1 else ''}"
    if years == 0:
        return day_part
    return f"{years} year{'s' if years != 1 else ''}, {day_part}"


def resolve_user_id(username: str) -> int:
    if not USERNAME_RE.match(username):
        raise RobloxError(
            f"'{username}' is not a valid Roblox username (3-20 letters, digits or underscores)."
        )
    response = _request(
        "https://users.roblox.com/v1/usernames/users",
        {"usernames": [username], "excludeBannedUsers": False},
    )
    data = response.get("data") or []
    if not data:
        raise UserNotFound(f"No Roblox user named '{username}'.")
    return int(data[0]["id"])


def fetch_avatar(user_id: int, size: int = 420) -> Optional[bytes]:
    """Return the headshot PNG for a user, or None when it cannot be loaded."""
    url = (
        f"https://www.roblox.com/headshot-thumbnail/image"
        f"?userId={user_id}&width={size}&height={size}&format=png"
    )
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def fetch_username_history(user_id: int, max_pages: int = 5) -> list:
    """Return every past username, following pagination cursors when present."""
    names = []
    cursor = None
    for _ in range(max_pages):
        url = f"https://users.roblox.com/v1/users/{user_id}/username-history?limit=100"
        if cursor:
            url += "&cursor=" + urllib.parse.quote(cursor)
        try:
            page = _request(url)
        except RobloxError:
            break
        for entry in page.get("data") or []:
            if "name" in entry:
                names.append(entry["name"])
        cursor = page.get("nextPageCursor")
        if not cursor:
            break
    return names


def _count(payload) -> Optional[int]:
    if isinstance(payload, dict) and isinstance(payload.get("count"), int):
        return payload["count"]
    return None


def summarize_collectibles(raw_items) -> list:
    """Group raw inventory entries by item and sort by total value."""
    grouped = {}
    for item in raw_items:
        key = item.get("assetId") or item.get("name")
        rap = int(item.get("recentAveragePrice") or 0)
        entry = grouped.setdefault(key, Collectible(item.get("name", "?"), rap, 0))
        entry.copies += 1
    return sorted(grouped.values(), key=lambda c: c.total, reverse=True)


def fetch_collectibles(user_id: int, max_pages: int = 10):
    """Return (collectibles, state); state is public, partial, private or unavailable."""
    raw = []
    cursor = None
    for _ in range(max_pages):
        url = f"https://inventory.roblox.com/v1/users/{user_id}/assets/collectibles?limit=100&sortOrder=Asc"
        if cursor:
            url += "&cursor=" + urllib.parse.quote(cursor)
        try:
            page = _request(url)
        except RobloxError as exc:
            if exc.status == 403 and not raw:
                return [], "private"
            return summarize_collectibles(raw), ("partial" if raw else "unavailable")
        raw.extend(page.get("data") or [])
        cursor = page.get("nextPageCursor")
        if not cursor:
            return summarize_collectibles(raw), "public"
    return summarize_collectibles(raw), "partial"


def fetch_profile(username: str, with_inventory: bool = True) -> Profile:
    user_id = resolve_user_id(username.strip())
    extras = {
        "friends": f"https://friends.roblox.com/v1/users/{user_id}/friends/count",
        "followers": f"https://friends.roblox.com/v1/users/{user_id}/followers/count",
        "following": f"https://friends.roblox.com/v1/users/{user_id}/followings/count",
        "groups": f"https://groups.roblox.com/v2/users/{user_id}/groups/roles",
    }
    with ThreadPoolExecutor(max_workers=7) as pool:
        main = pool.submit(_request, f"https://users.roblox.com/v1/users/{user_id}")
        pending = {key: pool.submit(_try, url) for key, url in extras.items()}
        history_future = pool.submit(fetch_username_history, user_id)
        inventory_future = pool.submit(fetch_collectibles, user_id) if with_inventory else None
        info = main.result()
        results = {key: future.result() for key, future in pending.items()}
        past = history_future.result()
        inventory = inventory_future.result() if inventory_future else ([], "skipped")

    groups = []
    for item in (results["groups"] or {}).get("data", []):
        group = item.get("group") or {}
        role = item.get("role") or {}
        groups.append(
            Group(group.get("name", "?"), role.get("name", "Member"), int(group.get("memberCount") or 0))
        )

    collectibles, state = inventory
    known = state in ("public", "partial")
    return Profile(
        id=user_id,
        username=info.get("name", username),
        display_name=info.get("displayName") or info.get("name", username),
        description=info.get("description") or "",
        created=parse_date(info.get("created")),
        banned=bool(info.get("isBanned", False)),
        verified=bool(info.get("hasVerifiedBadge", False)),
        friends=_count(results["friends"]),
        followers=_count(results["followers"]),
        following=_count(results["following"]),
        groups=groups,
        past_usernames=past,
        inventory=state,
        rap=sum(c.total for c in collectibles) if known else None,
        limiteds=sum(c.copies for c in collectibles) if known else None,
        collectibles=collectibles,
    )