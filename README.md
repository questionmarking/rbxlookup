# rbxlookup

[![CI](https://github.com/questionmarking/rbxlookup/actions/workflows/ci.yml/badge.svg)](https://github.com/questionmarking/rbxlookup/actions)
![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A colorful terminal lookup for public Roblox profiles: ASCII banner, gradient colors, stat cards, RAP, groups and account details, all in your command line. Only public data is used, no login and no API key.

## Install

```bash
pip install git+https://github.com/questionmarking/rbxlookup.git
```

## Usage

```bash
rbxlookup Example_Player            # look up one profile
rbxlookup Example_Player Other_User # look up several
rbxlookup                           # interactive mode: type usernames one after another
rbxlookup Example_Player --json     # raw data, handy for scripts
rbxlookup Example_Player --no-rap   # skip the inventory lookup (faster)
rbxlookup Example_Player --no-banner
```

If the `rbxlookup` command is not found, use `python -m rbxlookup` instead.

## Preview

Sample output (the real thing is in full color):

```
                          ██████╗ ██████╗ ██╗  ██╗
                          ██╔══██╗██╔══██╗╚██╗██╔╝
                          ██████╔╝██████╔╝ ╚███╔╝
                          ██╔══██╗██╔══██╗ ██╔██╗
                          ██║  ██║██████╔╝██╔╝ ██╗
                          ╚═╝  ╚═╝╚═════╝ ╚═╝  ╚═╝

                 R O B L O X   P R O F I L E   L O O K U P
                  public data  ·  no login  ·  no tracking

┏━ PROFILE ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                                                                          ┃
┃  Example  ✔                                                              ┃
┃  @Example_Player                                                         ┃
┃  ID 1234567    ● ACTIVE                                                  ┃
┃                                                                          ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
╭─ ABOUT ──────────────────────────────────────────────────────────────────╮
│ Builder, speedrunner and coffee enthusiast.                              │
╰──────────────────────────────────────────────────────────────────────────╯
╭───────────────────────╮ ╭──────────────────────╮ ╭───────────────────────╮
│                       │ │                      │ │                       │
│          214          │ │        1,893         │ │          57           │
│        FRIENDS        │ │      FOLLOWERS       │ │       FOLLOWING       │
│                       │ │                      │ │                       │
╰───────────────────────╯ ╰──────────────────────╯ ╰───────────────────────╯
╭─ COLLECTIBLES ───────────────────────────────────────────────────────────╮
│ 48,250  RAP      6  limiteds                                             │
│                                                                          │
│   Top items                                   Copies               RAP   │
│  ──────────────────────────────────────────────────────────────────────  │
│   Golden Crown                                     1            30,000   │
│   Neon Visor                                       2            13,000   │
│   Classic Fedora                                   3             5,250   │
│                                                                          │
╰──────────────────────────────────────────────────────────────────────────╯
╭─ ACCOUNT ────────────────────────────────────────────────────────────────╮
│      Joined  12 May 2016                                                 │
│ Account age  10 years, 219 days                                          │
│     Profile  https://www.roblox.com/users/1234567/profile                │
│  Past names  Example_Old                                                 │
╰──────────────────────────────────────────────────────────────────────────╯
╭─ GROUPS (2) ─────────────────────────────────────────────────────────────╮
│                                                                          │
│   Group                           Role                         Members   │
│  ──────────────────────────────────────────────────────────────────────  │
│   Brick Builders                  Moderator                     48,210   │
│   Speedrun Club                   Member                         3,120   │
│                                                                          │
╰──────────────────────────────────────────────────────────────────────────╯
```

## What it shows

- Display name, username, user ID, verified badge and ban status
- Profile description
- Friends, followers and following counts
- **RAP** (Recent Average Price) of the player's limited items, number of limiteds and the most valuable ones
- Join date, account age, past usernames and profile link
- Public groups with the player's role and member count

## About RAP

RAP is the sum of the recent average price of every limited item a player owns, counting each copy. It is only available when the player's inventory is public; otherwise the panel says so. Very large inventories are read page by page, and if Roblox stops answering midway the total is shown with a `+` since it may be incomplete.

## How it works

`rbxlookup` queries Roblox's public web endpoints (users, friends, groups and inventory) using only the Python standard library for networking, and [rich](https://github.com/Textualize/rich) for the display. Optional data that fails to load simply shows up as `—` instead of breaking the whole lookup.

## Notes

- For the best rendering on Windows, use [Windows Terminal](https://aka.ms/terminal) rather than the legacy console window.
- Roblox may rate limit requests if you spam lookups; wait a minute and try again.
- This project is not affiliated with or endorsed by Roblox Corporation.

## Development

```bash
git clone https://github.com/questionmarking/rbxlookup.git
cd rbxlookup
pip install -e ".[dev]"
pytest
```

## Project layout

| Path | Role |
| --- | --- |
| `src/rbxlookup/api.py` | talks to the Roblox endpoints and builds a `Profile` |
| `src/rbxlookup/ui.py` | banner, panels and tables |
| `src/rbxlookup/cli.py` | arguments, interactive mode and JSON output |
| `tests/` | unit tests with the network mocked |

## Roadmap

- [ ] Avatar headshot link
- [ ] Badge showcase
- [ ] Compare two profiles side by side

## License

MIT
