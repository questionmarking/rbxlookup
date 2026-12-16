"""Terminal rendering, built on rich."""
from __future__ import annotations

import shutil
import subprocess
from typing import Optional

from rich import box
from rich.align import Align
from rich.console import Console, Group as RenderGroup
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .api import Profile, account_age

ACCENT = "#4dd8ff"

LOGO = [
    "██████╗ ██████╗ ██╗  ██╗",
    "██╔══██╗██╔══██╗╚██╗██╔╝",
    "██████╔╝██████╔╝ ╚███╔╝ ",
    "██╔══██╗██╔══██╗ ██╔██╗ ",
    "██║  ██║██████╔╝██╔╝ ██╗",
    "╚═╝  ╚═╝╚═════╝ ╚═╝  ╚═╝",
]
GRADIENT = ["#ff4d8d", "#e04dc0", "#b24df0", "#7a6bff", "#4d9fff", "#4dd8ff"]


def banner() -> RenderGroup:
    rows = [Align.center(Text(line, style=f"bold {color}")) for line, color in zip(LOGO, GRADIENT)]
    rows.append(Text(""))
    rows.append(Align.center(Text("R O B L O X   P R O F I L E   L O O K U P", style="bold white")))
    rows.append(Align.center(Text("public data  ·  no login  ·  no tracking", style="dim")))
    return RenderGroup(*rows)


def _fmt(number) -> str:
    return "—" if number is None else f"{number:,}"


def _header(profile: Profile) -> Panel:
    name = Text(profile.display_name, style="bold white")
    if profile.verified:
        name.append("  ✔", style=f"bold {ACCENT}")
    handle = Text(f"@{profile.username}", style=ACCENT)
    status = Text("● BANNED", style="bold red") if profile.banned else Text("● ACTIVE", style="bold green")
    meta = Text.assemble((f"ID {profile.id}", "dim"), "    ", status)
    return Panel(
        RenderGroup(name, handle, meta),
        title="[bold]PROFILE[/]",
        title_align="left",
        border_style=ACCENT,
        box=box.HEAVY,
        padding=(1, 2),
    )


def _about(profile: Profile) -> Panel:
    if profile.description.strip():
        body = Text(profile.description.strip()[:600])
    else:
        body = Text("No description.", style="dim italic")
    return Panel(body, title="[bold]ABOUT[/]", title_align="left", border_style="#7a6bff", box=box.ROUNDED)


def _stat(label: str, value, color: str) -> Panel:
    body = RenderGroup(
        Align.center(Text(_fmt(value), style=f"bold {color}")),
        Align.center(Text(label.upper(), style="dim")),
    )
    return Panel(body, box=box.ROUNDED, border_style=color, padding=(1, 2))


def _stats(profile: Profile) -> Table:
    grid = Table.grid(expand=True, padding=(0, 1))
    for _ in range(3):
        grid.add_column(ratio=1)
    grid.add_row(
        _stat("Friends", profile.friends, "#ff4d8d"),
        _stat("Followers", profile.followers, "#b24df0"),
        _stat("Following", profile.following, "#4d9fff"),
    )
    return grid


def _collectibles(profile: Profile, limit: int = 5):
    if profile.inventory == "skipped":
        return None
    gold = "#ffd166"
    if profile.inventory == "private":
        body = Text("Inventory is private, so RAP is hidden.", style="dim italic")
    elif profile.rap is None:
        body = Text("Could not load the inventory right now.", style="dim italic")
    else:
        plus = "+" if profile.inventory == "partial" else ""
        summary = Text.assemble(
            (f"{profile.rap:,}{plus}", f"bold {gold}"),
            ("  RAP", "dim"),
            "      ",
            (f"{profile.limiteds:,}{plus}", f"bold {gold}"),
            ("  limiteds", "dim"),
        )
        if profile.collectibles:
            table = Table(box=box.SIMPLE_HEAD, expand=True, header_style=f"bold {gold}")
            table.add_column("Top items", no_wrap=True, overflow="ellipsis")
            table.add_column("Copies", justify="right")
            table.add_column("RAP", justify="right")
            for item in profile.collectibles[:limit]:
                table.add_row(Text(item.name), str(item.copies), f"{item.total:,}")
            body = RenderGroup(summary, table)
        else:
            body = RenderGroup(summary, Text("No collectibles.", style="dim italic"))
    return Panel(body, title="[bold]COLLECTIBLES[/]", title_align="left", border_style=gold, box=box.ROUNDED)


def _details(profile: Profile) -> Panel:
    table = Table.grid(padding=(0, 2))
    table.add_column(style="dim", justify="right")
    table.add_column()
    joined = profile.created.strftime("%d %B %Y") if profile.created else "unknown"
    table.add_row("Joined", joined)
    table.add_row("Account age", account_age(profile.created))
    table.add_row("Profile", Text(profile.url, style=f"underline {ACCENT}"))
    if profile.past_usernames:
        table.add_row("Past names", Text(", ".join(profile.past_usernames)))
    return Panel(table, title="[bold]ACCOUNT[/]", title_align="left", border_style="#4d9fff", box=box.ROUNDED)


def _groups(profile: Profile, limit: int = 8) -> Panel:
    if not profile.groups:
        body = Text("No public groups.", style="dim italic")
    else:
        table = Table(box=box.SIMPLE_HEAD, expand=True, header_style=f"bold {ACCENT}")
        table.add_column("Group", no_wrap=True, overflow="ellipsis")
        table.add_column("Role")
        table.add_column("Members", justify="right")
        for group in profile.groups[:limit]:
            table.add_row(Text(group.name), Text(group.role, style="dim"), f"{group.members:,}")
        extra = len(profile.groups) - limit
        body = table if extra <= 0 else RenderGroup(table, Text(f"+ {extra} more", style="dim"))
    return Panel(
        body,
        title=f"[bold]GROUPS[/] [dim]({len(profile.groups)})[/]",
        title_align="left",
        border_style="#e04dc0",
        box=box.ROUNDED,
    )


def can_show_avatar() -> bool:
    """True when chafa or viu is installed to draw images in the terminal."""
    return any(shutil.which(name) for name in ("chafa", "viu"))


def _render_avatar(console: Console, image: bytes, width: int = 32) -> None:
    """Draw the headshot PNG with the first available terminal renderer."""
    if shutil.which("chafa"):
        command = ["chafa", f"--size={width}", "--format=symbols", "--colors=256", "-"]
    elif shutil.which("viu"):
        command = ["viu", "-w", str(width), "-"]
    else:
        return
    try:
        result = subprocess.run(command, input=image, capture_output=True, timeout=8)
    except (subprocess.SubprocessError, OSError):
        return
    if result.returncode != 0 or not result.stdout:
        return
    rendered = result.stdout.decode("utf-8", errors="replace").rstrip()
    console.print(Text.from_ansi(rendered))


def render_profile(console: Console, profile: Profile, avatar: Optional[bytes] = None) -> None:
    if avatar:
        _render_avatar(console, avatar)
    console.print(_header(profile))
    console.print(_about(profile))
    console.print(_stats(profile))
    collectibles = _collectibles(profile)
    if collectibles is not None:
        console.print(collectibles)
    console.print(_details(profile))
    console.print(_groups(profile))


def render_error(console: Console, message: str) -> None:
    console.print(Panel(Text(message, style="red"), title="[bold red]OOPS[/]", title_align="left", border_style="red"))