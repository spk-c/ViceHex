# ViceHex — GTA VI Save Editor & Converter for PS5, Xbox, VIctory and Whiplash

<p align="center">
  <img src="assets/banner.png" alt="ViceHex GTA VI story mode save editor and converter for PS5, Xbox, VIctory and Whiplash" width="100%">
</p>

<p align="center">
  <strong>Edit GTA VI story saves on PS5, Xbox, VIctory and Whiplash. Transfer your GTA VI story progress from PS5 to VIctory on PC with the local save converter.</strong>
</p>

<p align="center"><a href="https://spk-c.github.io/ViceHex/">Project website</a> · <a href="ROADMAP.md">Roadmap</a> · <a href="https://www.youtube.com/watch?v=IYTdI7sJV00">Watch trailer</a></p>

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
  <a href="#convert-a-ps5-save-to-xbox-victory-or-whiplash">Save conversion</a> ·
  <a href="#features">Features</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="https://github.com/spk-c/ViceHex/issues">Feedback</a>
</p>

**ViceHex is a free, open-source GTA VI (GTA 6) story-mode save editor and savegame converter for PS5, Xbox, VIctory and Whiplash.** Change money, weapons, ammunition, character stats, skills, health and story progress. Move an exported PS5 story save to an Xbox-compatible destination without editing the live profile.

> **[v1.39.0 Public Beta](https://github.com/spk-c/ViceHex/releases/tag/v1.39.0):** Local presets, inventory transfers, expanded weapon and wardrobe editing, Xbox ASAV v2 editing, VIctory / Whiplash profile tools and the one-step PS5 converter. The maintainer reported successfully loading a converted PS5 story save in VIctory. Compatibility with other builds and the reverse direction remains unverified. Keep untouched original backups.

If ViceHex helped you, consider [starring the repository](https://github.com/spk-c/ViceHex) to support its open-source development.

## Watch the launch trailer

<p align="center">
  <a href="https://www.youtube.com/watch?v=IYTdI7sJV00"><img src="assets/social-preview.png" alt="Watch the ViceHex GTA VI save editor and converter launch trailer on YouTube" width="640"></a>
</p>

<p align="center"><a href="https://www.youtube.com/watch?v=IYTdI7sJV00"><strong>▶ Watch the ViceHex launch trailer on YouTube</strong></a></p>

## Quick guides

- [GTA 6 PS5 Save Editor – No Jailbreak](https://spk-c.github.io/ViceHex/gta-6-ps5-save-editor.html)
- [GTA 6 PS5 to PC Save Converter for VIctory](https://spk-c.github.io/ViceHex/gta-6-ps5-to-pc-save-converter.html)
- [GTA 6 Xbox Save Editor – Local ASAV Files](https://spk-c.github.io/ViceHex/gta-6-xbox-save-editor.html)
- [GTA 6 Whiplash Save Editor & Profile Converter](https://spk-c.github.io/ViceHex/gta-6-whiplash-save-editor.html)
- [GTA 6 Offline Save Editor – JSAV & ASAV](https://spk-c.github.io/ViceHex/gta-6-offline-save-editor.html)
- [GTA 6 Money Editor – Story Mode Save Editing](https://spk-c.github.io/ViceHex/gta-6-money-editor.html)

## Supported saves

| Save source | Editing | PS5-to-target conversion |
|---|---|---|
| PlayStation 5 | Built-in Data Transfer, no jailbreak; local inner ASAV v1 / JSAV | Source |
| Xbox | Exported ASAV v2 | Matching destination ASAV v2 template |
| VIctory / VIctory-NVIDIA | Local slots and full profile ZIPs | Complete import ZIP for an existing slot |
| Whiplash | Compatible Xbox-format saves and wrapped profile backups | Compatible Xbox-format destination profile |
| Decrypted JSAV v3 | Fully local editing, comparison and backups | Compatible destination template |

Xbox-compatible editing and conversion are **public beta features**. A PS5-to-VIctory conversion has been successfully loaded in-game, as reported by the maintainer. Real PS5 and Xbox inner-save decode/re-encode checks, a complete three-slot Whiplash backup round trip and maintainer-reported practical success support the workflow. A byte-verified output is not proof of compatibility with every game build. Direct Xbox console/cloud transfers, encrypted outer PS5 container conversion and GTA Online are not supported.

## Convert a PS5 save to Xbox, VIctory or Whiplash

1. Obtain your exported PS5-origin JSAV (SARC), inner ASAV v1 or decrypted `chives.dat`.
2. [Configure the optional verified ASAV codec](docs/OFFLINE_FILES.md#optional-asav-codec), then launch ViceHex in offline mode.
3. Open **Advanced file tools**. For a full profile, choose **PS5 → VIctory converter**; detect the local profile or open its ZIP, then select an existing destination story slot. For a standalone Xbox ASAV, use the cross-platform conversion panel with an original destination template.
4. Convert and download the result. The full-profile workflow automatically backs up the base ZIP and preserves unrelated story slots and storage.
5. For VIctory, use the game's native F1 → IMPORT SAVE workflow. For Whiplash, use its compatible local profile import procedure. Verify the story progress in the game before discarding any backup.

The converter retains destination slot metadata and verifies the decoded result byte-for-byte. It does not write into live profile files. Close the game while making a local profile snapshot. The encrypted PS5 transfer workflow uses [GarlicSaves](https://garlicsaves.com/); local editing and conversion of exported files do not.

[Full conversion and profile guide →](docs/OFFLINE_FILES.md#ps5--victory-converter-one-step-export)

## See ViceHex in action

<p align="center"><img src="assets/demo.gif" alt="ViceHex GTA VI save editor demo: overview and changing a sample bank balance" width="960"></p>

*Actual editor interface with simulated API responses and synthetic sample values. No console is connected and no real save is changed.*

## Features

See the [documentation index](docs/README.md) for user guides, compatibility limits, development and save-format research.

| Feature | What you can edit |
|---|---|
| Money | BuckMe bank balance and money boxes; experimental existing bed stash and existing empty checking account support |
| Weapons and ammo | Character inventories, guns, grenades and ammunition; experimental missing-ammo additions and observed weapon component variants |
| Health and armour | Health, armour and character attributes |
| Skills and stats | Strength, cardio, focus, growth capacities and save statistics |
| Story cheats | Unlock entries for the 61 mapped story-mode cheats |
| Map discovery | Reveal supported fog-of-war regions |
| Completion | Stunts, activities, challenges, collectibles, vehicles and more |
| Inventory inspection | Registered consumables, tools, clothing and vehicle records (read-only); separate experimental consumable quantity and donor-backed pocket item/parachute edits |
| Vehicle Editor | Inspect CRC32, model hashes and component states; experimental plate and light-state edits in supported records (initial PS5 success reported; persistence unverified); [research](docs/VEHICLE_RESEARCH.md) |
| Character appearance | Saved outfit and kit inspection, experimental cleaning, owned garment variants and donor garment import |
| World position | Experimental paired spawn-position changes; read-only gang/law heat inspection |
| Save data | Inspect decrypted sections and edit supported values |
| Local research | Compare JSAV / ASAV files, explore unknown hashes and inspect binary data |
| Save converter | PS5 → Xbox ASAV v2; compatible VIctory / Whiplash profile ZIP workflow |
| Local workspace | Up to 16 saves, individual original backups, verified batch edits and ZIP exports |
| Presets & transfers | Same-model weapon component variants, vehicle plate/RGB candidate, supported consumable quantities and reusable max-value profiles; preview and verified export |

ViceHex runs a local web panel with its own Vice City-inspired design and multiple interface languages. It does not automatically check for or install updates.

Version 1.39.0 adds local reference presets and reusable max-value profiles. These features are experimental and not included in older public downloads. See [preset workflow](docs/PRESET_RESEARCH.md) for limitations and supported fields.

## Download

Get [v1.39.0 Public Beta](https://github.com/spk-c/ViceHex/releases/tag/v1.39.0) or browse the [latest release](https://github.com/spk-c/ViceHex/releases/latest). All four native desktop builds passed their release smoke tests. For unreleased changes, [run from source](#run-from-source).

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

For local files, run `scripts\run_offline.bat` on Windows or `bash scripts/run_offline.sh` on Linux/macOS. Open `http://127.0.0.1:7284/offline.html` for the converter and profile tools. Configure the optional codec before launching when working with ASAV files.

The launch scripts create an isolated Python environment and install dependencies on first use. Useful flags: `--no-browser`, `--port N`, `--host ADDRESS`, `--allow NETWORKS`.

## Offline file workspace

Start with `--offline` to open a loopback-only workspace at port 7284. Import exported JSAV / ASAV files, edit up to 16 saves independently, compare files or download verified originals and edited copies. Advanced file tools also provide profile discovery, standalone ASAV conversion, the one-step PS5 converter and full VIctory / Whiplash-compatible ZIP workflows.

No GarlicSaves login is needed for local files. The optional pinned codec is required for ASAV; it is not bundled. The workspace holds edits in memory, so export your copies before closing it. See [offline file workflow](docs/OFFLINE_FILES.md).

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

Yes for exported inner saves: JSAV editing, supported ASAV editing with the optional codec, comparisons and profile conversion are local. Encrypted PS5 console transfers still require GarlicSaves.

### Can I edit Xbox, VIctory or Whiplash saves?

Yes. The development preview targets local exported Xbox-format ASAV v2 story saves and compatible VIctory / Whiplash profiles, including full title-directory ZIP backups. Editing and re-encoding require the separately supplied verified codec. Direct Xbox console or cloud transfer is not supported. See the [offline file workflow](docs/OFFLINE_FILES.md).

### Can I convert a PS5 save to Xbox, VIctory or Whiplash?

Yes, using the development conversion workflow with an exported PS5 inner save and a compatible existing Xbox-format destination template or profile. Conversion does not directly import an encrypted PS5 container or transfer it to an Xbox console. Back up the destination and check the converted save in your game.

### Does it work with GTA Online or other platforms?

ViceHex targets GTA VI story mode. GTA Online, PS4 and native PC save compatibility are not claimed.

### Is ViceHex free?

The project is GPLv3-licensed. Third-party services have their own terms and availability. ViceHex is not affiliated with Rockstar Games.

## Documentation

- [Offline editing, ASAV setup and save conversion](docs/OFFLINE_FILES.md)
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
