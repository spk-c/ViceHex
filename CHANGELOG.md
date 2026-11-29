# Changelog

## 1.39.0 (public beta candidate)

- Add local, reference-backed weapon configuration and vehicle plate/RGB presets, and supported consumable quantity transfers.
- Add reusable versioned max-value profiles, previewed against each target save, with explicit group selection and same-format verified export.
- Bind preset exports to input digests, validate exact compatible save version for reference transfers, and reject unexpected section changes.
- Add six preset regression tests, local HTTP/ASAV test-codec coverage and responsive preview/profile browser checks.
- Improve local file workspace layout on narrow screens.

## 1.38.1 (preview)

- Record maintainer-reported success with the new editor functions after commit 62c04c4. Platform, individual configurations and save/reload persistence were not specified; experimental safeguards remain enabled.

- Add experimental registered weapon kit inspection and named component variants in the Inventory tab, with exact model/kit/slot validation, existing-alternative switching and observed single-row replacements.
- Add three regression tests and four browser checks; no weapon paint writer or unverified arbitrary part IDs.

- Integrate experimental donor garment preview and verified same-format export into the offline Local files workspace; bind exports to both preview digests.
- Add focused read-only appearance comparison filters, including outfit/cached kit changes and makeup hashes. No hairstyle or beard writer without evidence.

- Add experimental owned garment variants in inactive saved outfits, matching character, family, slot and state; leave active outfit and script mirrors unchanged.
- Add source-only offline donor garment import with matching MasterVersion and registered wardrobe validation, new-file-only output, four regression tests and four browser checks.

- Add experimental existing consumable quantity edits within observed bounds and donor-backed additions of pocket items and a parachute; retain read-only unsupported items.
- Add three inventory regression tests and four responsive browser checks; preserve registered inventory structure and unrelated sections.

- Add atomic import of verified ViceHex multi-save archives and updated cross-platform documentation.

- Document the maintainer-reported successful PS5-to-VIctory in-game conversion and v1.38.0 availability; retain compatibility caveats.
- Keep jobs busy until process cleanup completes, including error paths; serialize cancellation and process registration.
- Reopen archives containing identical edited saves; validate exported archives and bound staged batch output and serialize expensive offline HTTP requests.
- Reject unknown nonzero JSAV trailing data rather than discard it; verify full ASAV title and slot identity for edits and conversions.
- Persist PS5 edit metadata tied to the encrypted image digest before library import; restore metadata only for the matching image.
- Add non-Windows VIctory data-path fallbacks and explicit offline.js syntax checks.
- Bound GarlicSaves ZIP extraction and atomically replace verified encrypted result files; retire completed recovery markers before deleting backup files.

- Add an Appearance tab with read-only saved outfit and cached kit inspection, and experimental character cleaning that changes only the three named dirt/sweat scalars.
- Include offline export support, four regression tests and four additional responsive browser checks.

- Inspect registered vehicle item, preset, owner, parking, property, mod-shop and radio associations; normalize signed SaveKeys for comparison.
- Add isolated experimental RepairCosts reset for observed small amounts on validated model/item pairs. It does not repair the vehicle or guarantee free repairs in-game.
- Add three regression tests and four responsive browser checks.

- Add an experimental observed RGB-triplet selector (not verified paint), read-only vehicle component hashes and registered inventory SaveKey associations.
- Extend the local vehicle comparison tool with model, component and RGB-candidate differences.
- Record the maintainer's successful follow-up console report without claiming separately confirmed repair or fuel behavior.

## 1.38.0 (preview)

- Accept full VIctory title-directory backups, normalize saves/storage paths, and omit diagnostic data. A real community backup with three story slots passed decode/edit/export checks and the maintainer reported a successful practical test.

- Add a dedicated PS5 → VIctory converter in the offline UI and CLI: source file, destination profile/slot, verified complete ZIP and automatic backup. Cross-platform loading remains experimental.
- Support ASAV v2 offline with the separately supplied pinned codec; real Xbox and PS5 inner-save decoding and round trips verified.
- Detect local VIctory profiles, read canonical full-profile ZIPs, preserve unrelated slots/storage and export a replacement ZIP with an exclusive verified backup.
- Extract PS5 SLAYER1 story data and convert inner ASAV files with a destination template, matching section IDs and byte-level re-decode validation.
- No live profile writes, PS5 system-container reconstruction or in-game cross-platform loading claims.
- Add separately selectable experimental condition reset and normalized-state fuel candidate on recognized extended vehicle records; neither is confirmed as a repair/refuel operation.
- Preserve CRC checks and unrelated blocks; add three regression tests and eight responsive browser checks.

- Parse and validate both observed vehicle block layouts; expand experimental plate support to matching extended records.
- Inspect saved component values and optionally reset existing named light-state values to an observed reference of 4.0. Initial PS5 success for both plate editing and light reset was reported by the project maintainer on 2026-11-29; save/reload persistence remains unverified.
- Add read-only before/after vehicle block comparison and seven regression tests.

## 1.37.1 (preview)

- Ship the audit fixes and recovery safeguards merged after the original 1.37.0 tag.
- Add native package smoke tests for the isolated offline service, including file inspection and blocked console routes.
- Include interrupted-import recovery instructions in desktop packages.
- Include the new offline launchers and verified ASAV extract/repack workflow from main.
- Include multi-save offline editing, verified archive exports, read-only save comparison and experimental vehicle plate editing.
- PS5 and real ASAV end-to-end compatibility remain unverified.

## 1.37.0 (preview)

- Preserve prior GarlicSaves downloads on errors; persist interrupted-import recovery journals and block affected uploads.
- Add weapon inventory round-trip, network failure and interrupted-import tests.
- Add an experimental Vehicle Editor with model-hash inspection, verified CRC32 and limited license-plate editing on recognized simple records.
- Preserve unrelated vehicle bytes, reject stale or unsupported records, retain generic vehicle-section write protection and exclude vehicle edits from cross-save copying.
- Add eight vehicle regression tests and four responsive browser checks.

- Add isolated offline ASAV/JSAV file import and export, with all nine visual editor tabs and no GarlicSaves login.
- Add original backup downloads, SHA-256 verification, CLI tools and optional externally supplied pinned ASAV codec.
- Replace JSON string matching with a linear scanner and restrict browser download URLs.
- Real PS5 ASAV restore and Android compatibility remain unverified.

- Roll back local import payload and manifests when persistence fails; retain recovery payload if rollback itself fails.
- Add synthetic tests for all 61 cheat unlocks, collectible counters, inventory integrity and original-save restore failures.

- Add synthetic level, character, challenge and meditation round-trip tests.
- Refuse console changes during jobs; harden transfer frame lengths, echo sequencing and registry allocation bounds; omit raw request-body hex from transfer logs.

- Fix IPv6 loopback binding, URL formatting and strict Host/Origin validation.
- Repair public-key regeneration when signing with a restored private key.
- Keep curl response headers separate from response bodies; add offline regression coverage.
- Consume bounded local POST bodies before returning 404 and reject oversized requests.
- Reject malformed JSAV section tables before editing, synchronize detail-cache access, and add synthetic world/fog tests.
- Add experimental missing ammunition for pistol, revolver, SMG and shotgun when the other protagonist has a corroborated registered ammo row and the receiving protagonist owns a matching weapon.
- Keep missing ammo separate from refill-all and cross-save copy; verify every original inventory row and registration after insertion.
- Add a read-only inventory inspector for consumables, tools, wardrobe and vehicles; rename Ammo tab to Inventory.
- Add nine synthetic inventory tests and four additional responsive browser checks.

- Add experimental existing bed-stash editing and filling already-existing empty checking boxes with corroborated money mirrors.
- Refuse ambiguous, unregistered or incompatible layouts, combined experimental money edits and automatic copying of these edits between saves.
- Add 14 synthetic money regression tests and eight additional browser checks.

- Refine the editor into a compact workspace with a unified save selector and section navigation, clearer typography, restrained colours, and mobile layouts.
- Retain all edit and risk semantics, add vertical keyboard navigation and preserve sidebar scroll position.
- Add a synthetic browser smoke test at four viewport sizes and refresh the demo screenshots.

## 1.36.4

- Restore the original Save Garage copyright notices, NOTICE terms and attribution in the documentation and app footer. Mark ViceHex modifications with their date. No functional or branding changes.

## 1.36.3

- Add a per-user Windows setup executable and SHA-256 checksum while retaining the portable ZIP.
- Build and test a separate macOS Intel x64 package alongside Apple Silicon.
- Verify installer contents against the portable build and test installation and removal on CI.
- Add synthetic editor round-trip and refusal tests for ammunition and statistics.
- Validate release assets per platform and architecture.

## 1.36.2

- Serve static web resources from a startup-built allowlist with fixed MIME types, excluding local backup files and unrelated data.
- Add four static-resource regression tests and document the outstanding transfer-listener review.
- Include a CycloneDX 1.6 Python build-environment inventory for every desktop package.
- Verify archive-linked inventories and source revisions before publishing.

## 1.36.1

- Require GarlicSaves authentication for batch-edit jobs.
- Return HTTP 400 for malformed JSON bodies and invalid slot arguments.
- Validate copy-edits and completion-preview requests before processing.
- Return HTTP 404 for unknown POST endpoints regardless of console/session state.
- Remove obsolete updater references.
- Add twelve HTTP regression tests using synthetic data.
- Support regular version tags for public beta releases, with release assets and individual SHA-256 checksums.

## 1.36.0 RC1

- Independent ViceHex branding and VX artwork.
- Redesigned local web interface.
- Removed the update checker and automatic installation.
- Added local JSAV analysis and research tools.
- Added cross-platform CI, repository privacy checks and desktop release workflow.
