import io

from rich.console import Console

from rbxlookup import ui


def capture(renderable=None, profile=None):
    console = Console(file=io.StringIO(), record=True, width=100)
    if profile is not None:
        ui.render_profile(console, profile)
    else:
        console.print(renderable)
    return console.export_text()


def test_banner_has_title():
    text = capture(ui.banner())
    assert "L O O K U P" in text and "██" in text


def test_profile_view_shows_everything(profile):
    text = capture(profile=profile)
    assert "Example" in text and "@Example_Player" in text
    assert "FRIENDS" in text and "3,456" in text
    assert "[VIP] Club" in text  # brackets in user data must not be eaten as markup
    assert "Old_Name" in text


def test_rap_panel(profile):
    text = capture(profile=profile)
    assert "COLLECTIBLES" in text and "2,500" in text and "Cool Hat" in text


def test_private_inventory_panel(profile):
    profile.inventory, profile.rap, profile.limiteds, profile.collectibles = "private", None, None, []
    assert "Inventory is private" in capture(profile=profile)


def test_skipped_inventory_hides_panel(profile):
    profile.inventory = "skipped"
    assert "COLLECTIBLES" not in capture(profile=profile)


def test_empty_profile_does_not_crash(profile):
    profile.friends = profile.followers = profile.following = None
    profile.groups, profile.description = [], ""
    text = capture(profile=profile)
    assert "No public groups" in text and "No description" in text


def test_render_profile_accepts_avatar_none(profile):
    console = Console(file=io.StringIO(), record=True, width=100)
    ui.render_profile(console, profile, avatar=None)
    assert "FRIENDS" in console.export_text()