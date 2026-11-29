# ViceHex roadmap

This is a public, community-driven roadmap, not a delivery guarantee. ViceHex targets GTA VI story-mode saves on PS5, Xbox, VIctory and Whiplash (local Xbox-format support in development preview). We do not claim GTA Online support or permanent god mode.

## Available now (public beta)

- [x] Local web editor, documented PS5 transfer workflow and backup support.
- [x] Local Xbox-format ASAV v2 editing and PS5-to-Xbox template conversion in development.
- [x] Release VIctory / Whiplash profile ZIP editing and PS5 conversion workflows in v1.38.0.
- [ ] Validate additional game versions and profiles.
- [x] Money, weapons, ammunition, stats and supported story-progress edits.
- [x] Offline inspection of already-decrypted JSAV files.
- [x] Experimental local file workspace and CLI for JSAV edits and optional verified external ASAV codec.
- [x] Integrate the visual editor tabs with the dedicated offline workspace.
- [x] Experimental Xbox / VIctory ASAV v2 editing, local profile discovery, verified full ZIP export and template-based conversion.
- [x] Initial PS5-to-VIctory conversion loaded in-game (maintainer-reported).
- [ ] Verify reverse Xbox-to-PS5 loading and additional cross-platform configurations.
- [ ] Verify an edited ASAV on an owned PS5.
- [ ] Investigate a separate, optional console helper workflow and Android compatibility (license and hardware verification required).
- [x] Windows x64, Linux x64 and macOS ARM64 desktop releases with SHA-256 files.
- [x] Cross-platform source tests and HTTP regression tests.
- [x] Public project website and installation documentation.

## Advanced editor roadmap

- [x] Experimental existing bed stash and existing empty checking-account support in current source (synthetic tests only).
- [ ] PS5 validation for both experimental money profiles; verify spending, save and reload.
- [ ] Research actual checking limit upgrades and missing account/wallet creation (do not use Family Savings boxes as checking funds).
- [x] Inventory: experimental missing ordinary ammo additions with observed donor rows and owned matching weapons (synthetic tests only).
- [x] Read-only registered inventory overview for consumables, tools, wardrobe and vehicles.
- [x] Experimental consumable quantity edits and donor-backed missing pocket items; parachute addition covered by synthetic tests.
- [ ] PS5 validation of missing-ammo, consumable and parachute edits; verify usable capacities and other tools.
- [x] Experimental weapon customization with 15 observed model/kit/slot groups (18 real decoded alternative edits verified in RAM).
- [x] Initial maintainer-reported success with the new editor functions, following the weapon customization update (2026-11-29).
- [ ] Record platform, per-configuration results and save/reload persistence; establish weapon finish and new attachment slot recipes from controlled comparisons.
- [x] Vehicle editor: identify outer CRC32 and implement experimental plate edits for validated simple records.
- [x] Parse both observed vehicle block layouts and add experimental light-state reset and component inspection.
- [x] Initial PS5 success for plate editing and light-state reset (maintainer report, 2026-11-29).
- [x] Add experimental empty-profile condition reset and separate normalized-state candidate; structural round trips verified only.
- [ ] Confirm separate condition reset and fuel candidate results and save/reload persistence (successful follow-up reported without individual results); confirm actual fuel field using controlled refuel comparison.
- [x] Add observed RGB-triplet experiment, read-only component hashes and inventory associations.
- [x] Identify four observed model/item pairs and expand the registered vehicle reference inspector.
- [x] Add experimental RepairCosts reset (nine real decoded record occurrences structurally verified in memory).
- [ ] Verify RepairCosts behavior in-game and establish model/preset and parking/ownership dependencies before enabling model swaps.
- [ ] Confirm RGB field semantics using a controlled paint change; identify tuning values and model-specific inventory references.
- [ ] Verify save/reload persistence and additional vehicle models on PS5; identify paint, tuning and model-specific references.
- [x] Character appearance: saved outfit/kit inspection and experimental dirt/sweat reset (18 decoded character occurrences verified in memory).
- [x] Experimental same-family owned garment substitutions in inactive outfits and source-only donor garment import (nine substitutions and two imports verified in RAM).
- [x] Local files wardrobe donor preview and verified same-format export; focused appearance comparison for controlled haircut/makeup research.
- [ ] Validate cleaning, outfit variants and donor clothing in-game; establish active outfit switching, hairstyle, beard, makeup and broader ownership rules from controlled saves.
- [x] Experimental paired spawn-position relocation and read-only faction/law heat counts (eight decoded save round trips in memory).
- [ ] Validate loading at known safe coordinates and collect nonzero heat samples before enabling heat changes.

- [x] Local experimental weapon preset transfer of supported component differences; vehicle plate/RGB preset and supported consumable transfer.
- [x] Reusable versioned max-value policy profiles and verified same-format preview/export.
- [ ] Expand preset coverage to controlled full weapon configurations, vehicle tuning/ownership and more inventory types; verify actual in-game loading.
- [ ] Build and smoke-test v1.39.0 desktop packages before publishing a release.

## Next: reliability

- [ ] Verify a complete backup, edit, encrypt and restore cycle on an owned PS5.
- [ ] Expand synthetic save fixtures for every supported editor section.
- [ ] Test cancellations, connection interruptions and restore failure recovery.
- [x] Validate published desktop packages on native platforms and add launch regressions.
- [x] Enable CodeQL and review the initial findings.
- [ ] Validate network-listener restrictions with actual PS5 transfer tests.
- [x] Add per-platform CycloneDX Python build inventories.
- [ ] Extend inventory coverage to bundled native libraries and vendored components.
- [ ] Improve error messages and troubleshooting guides.

## Later: usability and compatibility

- [x] Add macOS Intel builds and a per-user Windows installer to release CI.
- [ ] Obtain production signing and notarization for installers and macOS binaries.
- [ ] Improve accessibility and translation coverage.
- [ ] Document supported game and system versions from verified community reports.
- [ ] Expand the mapped hash database using reproducible research.

Use [Issues](https://github.com/spk-c/ViceHex/issues) for reproducible bugs, and do not attach private saves, console pairing files or credentials. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).
