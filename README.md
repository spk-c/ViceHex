# ViceHex — GTA VI Save Editor & Converter for PS5, Xbox, VIctory and Whiplash

<p align="center">
  <img src="assets/banner.png" alt="ViceHex GTA VI story mode save editor and converter for PS5, Xbox, VIctory and Whiplash" width="100%">
</p>

<p align="center">
  <strong>Edit GTA VI story saves on PS5, Xbox, VIctory and Whiplash. Convert PS5 saves to Xbox-compatible formats locally (development preview).</strong>
</p>

<p align="center"><a href="https://spk-c.github.io/ViceHex/">Project website</a> · <a href="ROADMAP.md">Roadmap</a></p>

<p align="center">
  <a href="https://github.com/spk-c/ViceHex/releases"><img alt="Downloads and releases" src="https://img.shields.io/github/v/release/spk-c/ViceHex?include_prereleases&label=download"></a>
  <a href="https://github.com/spk-c/ViceHex/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/spk-c/ViceHex/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="LICENSE"><img alt="GPL-3.0" src="https://img.shields.io/badge/license-GPL--3.0-blue"></a>
  <img alt="Windows Linux macOS" src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-555">
  <a href="https://github.com/spk-c/ViceHex/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/spk-c/ViceHex?style=flat"></a>
  <a href="https://github.com/spk-c/ViceHex/releases"><img alt="Total release asset downloads" src="https://img.shields.io/github/downloads/spk-c/ViceHex/total?label=asset%20downloads"></a>
</p>

<p align="center">
  <a href="https://github.com/spk-c/ViceHex/releases"><strong>Download ViceHex</strong></a> ·
  <a href="#quick-start-ps5-transfer">PS5 quick start</a> ·
  <a href="#cross-platform-save-conversion">Save conversion</a> ·
  <a href="#features">Features</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="https://github.com/spk-c/ViceHex/issues">Feedback</a>
</p>

**ViceHex is a free, open-source GTA VI (GTA 6) story-mode save editor and cross-platform save converter for PS5, Xbox, VIctory and Whiplash.** The Xbox / VIctory / Whiplash local workflow is currently in development preview. Edit money, weapons, ammo, character stats, skills, health, armour, story cheats, map discovery and completion progress in a local browser-based editor.

ViceHex transfers saves through the PS5's built-in Data Transfer feature. No jailbroken console is required. Save decryption, encryption and transfer-key services use [GarlicSaves](https://garlicsaves.com/) with your own account. Already-decrypted JSAV files can be inspected and edited offline with the local analysis tools. Xbox-compatible inner ASAV v2 saves and VIctory / Whiplash profiles are handled through the separate local file workflow, without the PS5 transfer service.

> **Preview release:** Back up your saves before experimenting. This is a story-mode editor, not an online mod menu or a guarantee of compatibility with every game update.

If ViceHex is useful to you, consider starring the repository to follow its development.

## Save compatibility

| Save source | Support |
|---|---|
| PlayStation 5 | Story-mode editing and built-in Data Transfer workflow without jailbreak; GarlicSaves account required for encrypted console transfers |
| Xbox | Development preview: edit exported inner ASAV v2 story saves; PS5-to-Xbox conversion using a matching destination template |
| VIctory / VIctory-NVIDIA | Development preview: local ASAV v2 editing and profile ZIP import/export; convert PS5 saves into an existing destination slot |
| Whiplash | Development preview: compatible Xbox-format story saves and wrapped profile backups; PS5 conversion uses the same Xbox-compatible destination workflow |
| Decrypted JSAV v3 | Local inspection, editing and comparison without a console or GarlicSaves account |
| Inner ASAV v1 (PS5) | Experimental local file editing with a separately supplied verified codec |

The Xbox / VIctory / Whiplash workflows target local exported story saves, not direct Xbox console or cloud-save access. The destination format and profile layout must be supported. The maintainer reports successful local use of the conversion workflow; actual VIctory file-level editing and conversion have also been byte-verified. A complete Whiplash backup with three story slots passed direct import, edit, re-encode and export verification. Compatibility with every game version, slot and profile is not guaranteed. These source-preview features may not yet be included in the downloadable release. Keep original backups.

## Cross-platform save conversion

| Source | Destination | Workflow |
|---|---|---|
| PS5 inner save (ASAV v1 / decrypted JSAV) | Xbox (ASAV v2) | Convert using an existing compatible Xbox destination template |
| PS5 inner save | VIctory / VIctory-NVIDIA | Convert into an existing destination slot in a local profile |
| PS5 inner save | Whiplash | Convert to Xbox-compatible ASAV v2 for a compatible local profile |

Open **Advanced file tools** in the development preview. Select the exported source save and a compatible destination template or profile, verify the converted copy, and retain the original destination backup. The optional pinned ASAV codec is required. This is local save-file conversion, not automatic console transfer or account migration. Encrypted outer PS5 containers must first be exported/decrypted through a supported workflow. See [offline file tools](docs/OFFLINE_FILES.md).

## See ViceHex in action

<p align="center"><img src="assets/demo.gif" alt="ViceHex GTA VI save editor demo: overview and changing a sample bank balance" width="960"></p>

*Actual editor interface with simulated API responses and synthetic sample values. No console is connected and no real save is changed.*

## Features

| Feature | What you can edit |
|---|---|
| Money | BuckMe bank balance and money boxes; experimental existing bed stash and existing empty checking account support |
| Weapons and ammo | Character inventories, guns, grenades and ammunition; experimental missing-ammo additions in current source |
| Health and armour | Health, armour and character attributes |
| Skills and stats | Strength, cardio, focus, growth capacities and save statistics |
| Story cheats | Unlock entries for the 61 mapped story-mode cheats |
| Map discovery | Reveal supported fog-of-war regions |
| Completion | Stunts, activities, challenges, collectibles, vehicles and more |
| Inventory inspection | Registered consumables, tools, clothing and vehicle records (read-only) |
| Vehicle Editor | Inspect CRC32, model hashes and component states; experimental plate and light-state edits in supported records (initial PS5 success reported; persistence unverified); [research](docs/VEHICLE_RESEARCH.md) |
| Save data | Inspect decrypted sections and edit supported values |
| Local research | Compare JSAV files, explore unknown hashes and inspect binary data |

ViceHex runs a local web panel with its own Vice City-inspired design and multiple interface languages. It does not automatically check for or install updates.

## Download

Get the current desktop preview from [Latest Release](https://github.com/spk-c/ViceHex/releases/latest). The download badge counts all release asset downloads, including checksum files; it is not a unique-user count.

| Platform | Preview package | Start |
|---|---|---|
| Windows x64 | `ViceHex-<version>-windows-x64-setup.exe` or `ViceHex-<version>-windows-x64-desktop.zip` | Run setup (per-user, no administrator rights) or extract the portable ZIP and run `ViceHex.exe` |
| Linux x64 | `ViceHex-<version>-linux-x64-desktop.tar.gz` | Extract and run `./ViceHex --open` |
| macOS ARM64 (Apple Silicon) | `ViceHex-<version>-macos-arm64-desktop.zip` | Extract and open `ViceHex.app` |
| macOS x64 (Intel) | `ViceHex-<version>-macos-x64-desktop.zip` | Extract and open `ViceHex.app` |

Compare the archive's SHA-256 digest with its accompanying `.sha256` file before running it. Starting with v1.36.2, each package also has a [CycloneDX Python build-environment inventory](docs/BUILD_INVENTORY.md) (`.cdx.json`). Desktop previews are not production-signed; review platform warnings rather than disabling system protections. Builds are tested in CI, but a successful build does not verify end-to-end PS5 transfers.

## Quick start (PS5 transfer)

1. Download and extract ViceHex or [run from source](#run-from-source).
2. Connect your PS5 and computer to the same trusted home network.
3. Open ViceHex, sign in to GarlicSaves and follow the pairing instructions.
4. Download a story-mode save. Keep an untouched backup.
5. Edit supported fields, save the changes and transfer the save back to the console.

The editor is served locally at `http://127.0.0.1:7283/` by default. Windows users may need to allow the PS5 transfer connection on their private network (TCP 1004–1006). See the [transfer troubleshooting guide](docs/transfer-network.md).

## How it works

The PS5's built-in Data Transfer feature moves the save between console and computer. ViceHex maintains local backups and exposes supported save fields in the browser. The GarlicSaves service handles the cryptographic operations and transfer keys needed for the PS5 workflow.

The web interface and editing engine run on your computer. The PS5 workflow is **not completely offline** because it needs GarlicSaves. Do not expose the local service directly to the internet or share your pairing files, worker keys or saves.

## Run from source

Requirements: Python 3.11+ recommended, Git and a trusted local network for console transfers. The dependency list is in [requirements.txt](requirements.txt).

```sh
git clone https://github.com/spk-c/ViceHex.git
cd ViceHex
```

**Windows**

```bat
scripts\run_from_source.bat --open
```

**Linux / macOS**

```sh
./scripts/run_from_source.sh --open
```

The launch scripts create an isolated Python environment and install dependencies on first use. Useful flags: `--no-browser`, `--port N`, `--host ADDRESS`, `--allow NETWORKS`.

## Offline file workspace (experimental)

Open **Advanced file tools** in the web panel, or start with `--offline` (loopback only, port 7284) for the full visual editor, to inspect or edit an exported JSAV file without a GarlicSaves account. Optional ASAV support requires a separately supplied verified codec. See [offline file workflow](docs/OFFLINE_FILES.md). Outer PS5 containers still require a separate transfer mechanism. Xbox / VIctory / Whiplash support in development uses exported inner ASAV v2 files and a separately supplied pinned codec; direct console or cloud transfer is not supported.

**PS5 → VIctory converter (experimental):** Select a decrypted PS5 story save (JSAV, ASAV v1 or chives.dat), detect your local VIctory profile or open its export ZIP, choose a destination slot, and download a complete F1-import ZIP in a single workflow. The original profile is backed up automatically; direct console/cloud access and in-game cross-platform compatibility are not verified.

**Xbox / VIctory-NVIDIA (experimental):** ASAV v2 story saves can be opened locally with the verified optional codec. Advanced file tools detect local profiles, import full VIctory ZIPs, preserve other slots and storage when exporting a replacement ZIP, and automatically retain an original backup. Cross-platform inner ASAV conversion is verified by section IDs and a decode round trip; loading converted saves in-game is not yet verified.

## Advanced money editing (experimental, current source)

Existing bed stash and empty checking-account profiles are detected only when the inventory and statistic mirrors agree. Other balances are locked for the stash profile. Empty checking-account edits can fill existing, known boxes but cannot create accounts or upgrade bank limits. These new paths have synthetic regression tests; ViceHex has not yet verified them on a PS5. See [advanced money research](docs/ADVANCED_MONEY.md).

## Offline JSAV analysis

For already-decrypted GTA VI save files, no PS5, GarlicSaves account or network is needed for these analysis commands:

```sh
python engine/local_analysis.py inspect PATH_TO_JSAV
python engine/local_analysis.py diff ORIGINAL EDITED --limit 500
python engine/local_analysis.py hex PATH_TO_JSAV --offset 0x100 --length 256
python engine/local_analysis.py edit-copy ORIGINAL NEW_FILE edits.json
```

The structured diff compares sections by hash rather than offset. Keep original files unchanged and work on copies.

## FAQ

### Does ViceHex work on a normal PS5 without jailbreak?

The console transfer workflow uses the built-in PS5 Data Transfer feature, not a jailbreak. Compatibility depends on the console, network, game version and external service.

### Can I edit GTA VI money and unlock story cheats?

Yes, supported fields include bank money, weapons, ammo, character stats and the mapped story cheat unlock entries. Not every unknown save value or gameplay behavior is supported.

### Does ViceHex provide god mode or never wanted?

ViceHex edits supported health and story cheat fields. Permanent god mode and never wanted are not advertised as verified features. See the [save research documentation](docs/SCRIPT_LAW_RESEARCH.md) for investigation status.

### Can I use ViceHex completely offline?

Local analysis of decrypted JSAV files works offline. The normal encrypted PS5 save transfer workflow requires GarlicSaves.

### Can I edit Xbox, VIctory or Whiplash saves?

Yes. The development preview targets local exported Xbox-format ASAV v2 story saves and compatible VIctory / Whiplash profiles, including full title-directory ZIP backups. Editing and re-encoding require the separately supplied verified codec. Direct Xbox console or cloud transfer is not supported. See the [offline file workflow](docs/OFFLINE_FILES.md).

### Can I convert a PS5 save to Xbox, VIctory or Whiplash?

Yes, using the development conversion workflow with an exported PS5 inner save and a compatible existing Xbox-format destination template or profile. Conversion does not directly import an encrypted PS5 container or transfer it to an Xbox console. Back up the destination and check the converted save in your game.

### Does it work with GTA Online or other platforms?

ViceHex targets GTA VI story mode. GTA Online, PS4 and native PC save compatibility are not claimed.

### Is ViceHex free?

The project is GPLv3-licensed. Third-party services have their own terms and availability. ViceHex is not affiliated with Rockstar Games.

## Documentation

- [Local analysis guide](docs/LOCAL_ANALYSIS.md)
- [PS5 network troubleshooting](docs/transfer-network.md)
- [Save-format hash database](docs/HASH_DATABASE.md)
- [ScriptLaw research](docs/SCRIPT_LAW_RESEARCH.md)
- [API reference](docs/API.md)
- [Changelog](CHANGELOG.md)

## Development

Contributions and reproducible bug reports are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). CI tests Python and JavaScript on Windows, Linux and macOS. Release builds are generated by GitHub Actions.

Please use synthetic test fixtures and never upload personal saves or credentials.

## License and credits

Based on Save Garage by NotHGM. See [full attribution](CREDITS.md#vicehex).

Save Garage © 2026 NotHGM. ViceHex is a modified version of Save Garage, not the official Save Garage, and is not made, checked or supported by NotHGM. Modified by ViceHex on 2026-11-29. See [modification notices](docs/MODIFICATIONS.md).

ViceHex is distributed under [GNU GPL v3](LICENSE). See [NOTICE](NOTICE), [third-party credits](CREDITS.md) and [image sources](ui/art/CREDITS.md).

Grand Theft Auto VI, GTA VI and related game assets belong to Rockstar Games / Take-Two Interactive. ViceHex is an unofficial fan-made tool and is not affiliated with, approved by or endorsed by them.
