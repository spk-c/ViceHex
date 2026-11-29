## ViceHex 1.39.0 - Presets and advanced story editing (Public Beta)

- Local weapon presets: transfer compatible observed component differences for the same model/kit, with exclusions shown.
- Vehicle presets: transfer validated plate and observed RGB-like values for a unique matching model and layout; not a full tuning/model import.
- Inventory transfer: supported consumable quantities; existing wardrobe donor import remains separate.
- Reusable Max Everything policy: supported existing cash/checking, known ammo loads, consumables, health and armour. Preview before export; no arbitrary stat changes or story unlocks.
- Offline preview binds target/reference SHA-256 digests and verifies the rebuilt JSAV or ASAV round trip. Originals stay untouched.

Experimental public beta. The release workflow gates publication on native package smoke tests and complete checksum/build-inventory verification. The preset features passed 214 source regression tests, 64 responsive browser checks and nine real decoded max-profile structural tests. Full independent donor coverage, real ASAV preset export and in-game loading of the new preset workflows remain unverified.

### Additional editor improvements

- Experimental weapon customization, supported consumable editing and donor-backed pocket items.
- Experimental owned garment variants, local wardrobe import and focused appearance comparison.
- Experimental saved spawn-position changes and read-only gang/law state inspection.
- Native Windows x64 installer and portable package, Linux x64, macOS Apple Silicon and Intel packages; SHA-256 files and Python build-environment inventories.

See [CHANGELOG.md](https://github.com/spk-c/ViceHex/blob/main/CHANGELOG.md) for the full version history and [documentation](https://github.com/spk-c/ViceHex/tree/main/docs) for supported formats and limitations.
