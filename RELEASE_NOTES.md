## ViceHex 1.36.1 — Public Beta

API reliability and validation update for the GTA VI PS5 story-mode save editor.

### Fixed
- Require GarlicSaves sign-in before a batch-edit job starts.
- Reject non-object JSON, malformed requests and invalid save-slot identifiers before processing.
- Validate copy-edits and completion-preview arguments.
- Return HTTP 404 for unknown POST routes independently of console/session state.
- Preserve local Host and Origin checks; remove obsolete updater references.

### Testing
- 12 new HTTP regression tests using synthetic state.
- 36 local unit tests passed before tagging.
- Windows x64, Linux x64 and macOS ARM64 desktop packages are built by CI and published with individual SHA-256 files.

### Downloads
Extract the complete archive and launch ViceHex. Verify its SHA-256 first. Keep an untouched backup of your save and the existing application data folder. Encrypted PS5 transfers require GarlicSaves. Windows and macOS binaries are not production-signed; review platform warnings.

This is a public beta, not a guarantee of compatibility with every game update. Actual PS5 transfers still need end-to-end testing.
