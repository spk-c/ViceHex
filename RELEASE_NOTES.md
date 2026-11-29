## ViceHex 1.39.0 - Presets and advanced story editing (Public Beta)

- Local weapon presets: transfer compatible observed component differences for the same model/kit, with exclusions shown.
- Vehicle presets: transfer validated plate and observed RGB-like values for a unique matching model and layout; not a full tuning/model import.
- Inventory transfer: supported consumable quantities; existing wardrobe donor import remains separate.
- Reusable Max Everything policy: supported existing cash/checking, known ammo loads, consumables, health and armour. Preview before export; no arbitrary stat changes or story unlocks.
- Offline preview binds target/reference SHA-256 digests and verifies the rebuilt JSAV or ASAV round trip. Originals stay untouched.

Experimental public beta. The release workflow gates publication on native package smoke tests and complete checksum/build-inventory verification. The preset features passed 214 source regression tests, 64 responsive browser checks and nine real decoded max-profile structural tests. Full independent donor coverage, real ASAV preset export and in-game loading of the new preset workflows remain unverified.

## Previous: ViceHex 1.38.1 - Save integrity and stability update (Public Beta)

### Bug fixes and reliability

- Fix reopening archives containing identical edited saves and validate archives before export.
- Keep jobs busy until process cleanup completes, including failure paths.
- Reject unsupported nonzero JSAV trailing data rather than silently discarding it.
- Persist PS5 edit metadata tied to the exact encrypted image before library import.
- Verify ASAV slot and title identity during edit, repack and destination-template conversion.
- Add conventional non-Windows VIctory data-path fallbacks; explicit root overrides remain supported.
- Bound cloud ZIP extraction, reject ambiguous archive paths and stage encrypted images before atomic replacement.
- Retire completed recovery journal markers before deleting backup payloads.
- Bound staged batch outputs and serialize expensive offline HTTP requests.

### Additional editor improvements since 1.38.0

- Import verified multi-save backup archives into the offline workspace.
- Read-only character outfit and cached-kit inspection, with experimental cleaning of named dirt/sweat fields.
- Vehicle association inspection, observed RGB-like presets and experimental repair-cost reset. These are not verified paint, repair or fuel commands.
- Updated documentation and project website for PS5, Xbox, VIctory and Whiplash.

### Validation and limitations

All six confirmed findings from the 1.38 audit have regression coverage. Three real Whiplash story slots passed edit, re-encode, repack, same-format template conversion and ZIP export checks without modifying the original. The maintainer reported successfully loading a PS5-to-VIctory converted story save in-game. Live PS5/GarlicSaves tests of the new fixes, actual non-Windows VIctory installation paths, reverse conversion and general cross-platform gameplay compatibility remain unverified.

Local exported Xbox-format ASAV v2 editing and PS5-to-compatible-profile conversion require the optional separately supplied pinned codec. No direct Xbox console/cloud transfer or PS5 outer system-container reconstruction. Encrypted PS5 console transfers still use GarlicSaves. Keep original backups.

Windows x64, Linux x64 and macOS ARM64/x64 desktop previews. See docs/OFFLINE_FILES.md and docs/SAVE_RECOVERY.md.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage).
ViceHex is a modified version of Save Garage, not the official Save Garage. Modified by ViceHex on 2026-11-29. See LICENSE, NOTICE and CREDITS.md.
