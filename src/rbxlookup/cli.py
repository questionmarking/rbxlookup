"""Command line entry point."""
from __future__ import annotations

import argparse
import json
import sys

from rich.console import Console
from rich.markup import escape
from rich.prompt import Prompt

from . import __version__, api, ui


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="rbxlookup", description="Look up public Roblox profiles.")
    parser.add_argument("usernames", nargs="*", help="Roblox username(s); leave empty for interactive mode")
    parser.add_argument("--json", action="store_true", help="print raw data as JSON instead of the pretty view")
    parser.add_argument("--no-banner", action="store_true", help="hide the ASCII banner")
    parser.add_argument("--no-rap", action="store_true", help="skip the inventory (RAP) lookup, which is faster")
    parser.add_argument("--no-avatar", action="store_true", help="skip the avatar headshot lookup")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _force_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def lookup(console: Console, username: str, with_inventory: bool = True, with_avatar: bool = True) -> bool:
    try:
        with console.status(f"[{ui.ACCENT}]Looking up {escape(username)}…[/]", spinner="dots"):
            profile = api.fetch_profile(username, with_inventory=with_inventory)
    except api.RobloxError as exc:
        ui.render_error(console, str(exc))
        return False
    avatar = None
    if with_avatar and ui.can_show_avatar():
        avatar = api.fetch_avatar(profile.id)
    ui.render_profile(console, profile, avatar)
    return True


def interactive(console: Console, with_inventory: bool = True, with_avatar: bool = True) -> None:
    while True:
        name = Prompt.ask(
            f"[bold {ui.ACCENT}]❯ Roblox username[/] [dim](Enter to quit)[/]",
            console=console,
            default="",
            show_default=False,
        ).strip()
        if not name:
            console.print("[dim]Bye![/]")
            return
        lookup(console, name, with_inventory, with_avatar)
        console.print()


def run_json(usernames, with_inventory: bool = True) -> int:
    if not usernames:
        print("error: --json needs at least one username", file=sys.stderr)
        return 2
    results, code = [], 0
    for name in usernames:
        try:
            results.append(api.fetch_profile(name, with_inventory=with_inventory).to_dict())
        except api.RobloxError as exc:
            print(f"error: {exc}", file=sys.stderr)
            code = 1
    if results:
        print(json.dumps(results[0] if len(results) == 1 else results, indent=2, ensure_ascii=False))
    return code


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    _force_utf8()
    with_inventory = not args.no_rap
    with_avatar = not args.no_avatar
    if args.json:
        return run_json(args.usernames, with_inventory)

    console = Console()
    if not args.no_banner:
        console.print(ui.banner())
        console.print()

    if args.usernames:
        outcomes = [lookup(console, name, with_inventory, with_avatar) for name in args.usernames]
        return 0 if all(outcomes) else 1

    if not sys.stdin.isatty():
        ui.render_error(console, "No username given. Run `rbxlookup <username>`.")
        return 2
    try:
        interactive(console, with_inventory, with_avatar)
    except (KeyboardInterrupt, EOFError):
        console.print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())