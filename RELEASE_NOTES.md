## ViceHex 1.36.2 — Public Beta

Security hardening and release transparency update.

- Static UI resources now use a startup-built allowlist and fixed MIME types. Local backups and unrelated files are not served.
- Four previous CodeQL web-server findings are closed in the follow-up scan. Six medium-severity PS5 network-listener findings remain under review.
- Each Windows x64, Linux x64 and macOS ARM64 archive is accompanied by a SHA-256 checksum and a CycloneDX Python build-environment inventory, linked to the archive and source commit.
- Native executable smoke tests and release asset verification are required before publication.

Keep an untouched backup of your saves and application data. The encrypted PS5 workflow requires GarlicSaves. Windows and macOS binaries are not production-signed. This remains a public beta; actual PS5 end-to-end transfer testing is outstanding.

See [build inventory scope](https://github.com/spk-c/ViceHex/blob/main/docs/BUILD_INVENTORY.md) and [security review](https://github.com/spk-c/ViceHex/blob/main/docs/SECURITY_REVIEW.md).
