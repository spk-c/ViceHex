# Changelog

## 1.37.0 (preview)

- Add isolated offline ASAV/JSAV file import and export, with all nine visual editor tabs and no GarlicSaves login.
- Add original backup downloads, SHA-256 verification, CLI tools and optional externally supplied pinned ASAV codec.
- Replace JSON string matching with a linear scanner and restrict browser download URLs.
- Real PS5 ASAV restore and Android compatibility remain unverified.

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
