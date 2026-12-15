from datetime import datetime, timezone

import pytest

from rbxlookup.api import Collectible, Group, Profile


@pytest.fixture
def profile():
    return Profile(
        id=42,
        username="Example_Player",
        display_name="Example",
        description="Hi [there], I build things.",
        created=datetime(2016, 5, 12, tzinfo=timezone.utc),
        verified=True,
        friends=12,
        followers=3456,
        following=7,
        groups=[Group("[VIP] Club", "Member", 1500)],
        past_usernames=["Old_Name"],
        inventory="public",
        rap=2500,
        limiteds=3,
        collectibles=[Collectible("Cool Hat", 1000, 2), Collectible("Rare Gear", 500, 1)],
    )
