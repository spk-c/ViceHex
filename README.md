# ViceHex

[![CI](https://github.com/spk-c/ViceHex/actions/workflows/ci.yml/badge.svg)](https://github.com/spk-c/ViceHex/actions/workflows/ci.yml) [![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue.svg)](LICENSE)

**ViceHex is a free, open-source save editor for GTA VI story-mode saves on PS5 — no jailbreak, no mod menu.**

It runs on your own computer, talks to the PS5 over your home network through the console's own Data Transfer
feature, and edits the save through a web interface: money, ammo, guns, stats, levels, the 100% completion
checklist, the game's story cheats, and the map's fog of war.

![ViceHex](assets/banner.png)

- [What you can edit](#what-you-can-edit)
- [How it works](#how-it-works)
- [Get started](#get-started)
- [Run from source](#run-from-source)
- [Local analysis tools](#local-analysis-tools)
- [Documentation](#documentation)
- [Project layout](#project-layout)
- [Updates](#updates)
- [Requirements](#requirements)
- [License](#license)

## What you can edit

- **Money** — BuckMe's bank and the bank's own money boxes, with extra $85,000 stacks where the save allows them
- **Ammo** — per weapon, up to a full load where the game's limit is known
- **Guns** — give either character any weapon from the compendium, with its grenades
- **Stats** — every stat in the save with its readable name where known
- **World** — time of day, health (up to the game's 250), armour, the characters' attributes, skills, levels,
  growth capacities, criminal profile and the relationship
- **Fog of war** — reveal map regions; ViceHex knows 722 of the map's 889 regions
- **Completion** — the game's 100% checklist: stunts, compendium, discovery, challenges, gyms, activities, tasks,
  gangs, robberies, fencing, hoops, vehicles, collectibles, and the 61 story-mode cheats
- **Save data** — browse any section of the decrypted save and edit individual values, with the same limits the
  World tab keeps to

## How it works

1. ViceHex pairs with your PS5 once, through the console's **Data Transfer** feature — the same one the system
   uses for transfers, so no jailbreak or devkit is needed.
2. Your GTA VI saves are **downloaded, backed up and decrypted** (decryption goes through
   [GarlicSaves](https://garlicsaves.com/), which you sign in to once in the page).
3. You edit in the web interface; ViceHex re-encrypts the save and sends it back to the PS5.

Everything runs locally: the web UI is served by a small Python service on your own machine (default port 7283,
`127.0.0.1` only unless you tell it otherwise with `--host`). Nothing leaves your computer except the GarlicSaves
sign-in and the requests needed to decrypt and encrypt saves.

## Get started

For published releases, download the appropriate package from [Releases](https://github.com/spk-c/ViceHex/releases). If no package is available yet, run from source:

| Platform | Package | What it does |
|---|---|---|
| Windows 10/11 | `ViceHex-<version>-windows-x64.zip` | portable: double-click `Start ViceHex.bat` |
| macOS | `ViceHex-<version>-macos.zip` | double-click `Start ViceHex.command`; sets up its own Python environment on first run |
| Linux | `ViceHex-<version>-linux-x64.tar.gz` | self-contained: run `./ViceHex --open` |

Then: unzip the whole package into a new folder, start it, and follow the steps in the page (search for the
console, pair once, download the saves). Your PS5 needs to reach the computer — on a private home network, allow
the firewall prompt when it appears.

**Windows note:** the PS5 protocol uses TCP ports 1004–1006. If no data connection arrives after pairing, see
[docs/transfer-network.md](docs/transfer-network.md) for a firewall rule that allows it on your home network.

## Run from source

Python 3.9+ and two dependencies (`cryptography`, `psutil`):

```bat
:: Windows
scripts\run_from_source.bat --open
```

```sh
# macOS / Linux
./scripts/run_from_source.sh --open
```

Useful flags (see `--help`): `--no-browser`, `--port N`, `--host ADDRESS`, `--allow NETWORKS`.

## Local analysis tools

For already-decrypted JSAV files — no PS5, no GarlicSaves, no network:

```bat
py -3.11 engine\local_analysis.py inspect PATH_TO_JSAV
py -3.11 engine\local_analysis.py diff ORIGINAL EDITED --limit 500
py -3.11 engine\local_analysis.py hex PATH_TO_JSAV --offset 0x100 --length 256
py -3.11 engine\local_analysis.py edit-copy ORIGINAL NEW_FILE edits.json
```

The structured diff compares sections by hash instead of offset. See
[docs/LOCAL_ANALYSIS.md](docs/LOCAL_ANALYSIS.md).

## Documentation

- [docs/API.md](docs/API.md) — every `/api` endpoint, request and response
- [docs/transfer-network.md](docs/transfer-network.md) — PS5 data connection and firewall setup
- [docs/LOCAL_ANALYSIS.md](docs/LOCAL_ANALYSIS.md) — the offline JSAV tools
- [ui/art/CREDITS.md](ui/art/CREDITS.md) — image credits and licences

## Project layout

| Path | What it is |
|---|---|
| `engine/` | the Python service: PS5 protocol, save editing, completion data, hash-name database |
| `ui/` | the web interface (vanilla JS, no build step) and its 12 languages |
| `vendor/` | vendored third-party code ([GarlicTransfer](https://github.com/earthonion/GarlicTransfer), GarlicSaves PoC) |
| `scripts/` | packaging and release signing (`package_release.sh`, `sign_release.py`, per-OS build scripts) |
| `docs/` | API, network and analysis documentation |
| `data/` | runtime data: consoles, backups, the local hash database (not part of the repo) |
| `tests/` | test scripts |

## Updates

ViceHex does not check for, download or install updates automatically. New releases can be downloaded manually.

## Requirements

- Python 3.9+ (the Windows package bundles its own)
- Dependencies: `cryptography`, `psutil` — that's all
- A PS5 on the same home network, and a [GarlicSaves](https://garlicsaves.com/) account for decryption
- Windows 10/11, macOS or Linux

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md) and [SECURITY.md](SECURITY.md). CI checks Windows, Linux and macOS. Manual builds are available through GitHub Actions; a real PS5 transfer is not part of CI.

## License

ViceHex is free software under the **GNU GPL v3**, see `LICENSE` and `NOTICE`.

ViceHex is a fan-made tool, not made, approved or endorsed by Rockstar Games or Take-Two Interactive. Grand
Theft Auto VI and all related assets are © Rockstar Games / Take-Two Interactive; the GPL covers ViceHex's own
code and drawings only.


## Credits

See [NOTICE](NOTICE) and [CREDITS.md](CREDITS.md) for the applicable license terms and original authors.
