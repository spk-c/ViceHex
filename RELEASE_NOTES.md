## ViceHex 1.36.3 — Public Beta

### New downloads
- Windows x64 per-user setup executable (no administrator rights required), plus the existing portable ZIP.
- Separate native macOS Intel x64 and Apple Silicon ARM64 packages.
- Linux x64 portable archive remains available.
- SHA-256 checksums for every download; CycloneDX Python build inventories for each portable archive.

### Reliability
- Native smoke tests on all four platform/architecture combinations.
- Windows installation and uninstallation checks, including byte-for-byte comparison with the tested portable package.
- New synthetic save round-trip tests for ammunition and statistics, including stale edits, range validation, preserving unrelated sections and combined edits.
- Validate all fourteen release assets before publication.

This remains a public beta. Windows and macOS binaries are not production-signed or notarized. Keep an untouched backup of your saves. The encrypted PS5 workflow requires GarlicSaves; real PS5 end-to-end testing is still outstanding. The installer does not remove application save data on uninstall.
