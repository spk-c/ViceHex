# Security policy

ViceHex is intended for local, user-owned PS5 story-mode saves. Keep the service on loopback unless local network access is required. Do not expose it directly to the internet.

Report vulnerabilities privately through GitHub private vulnerability reporting if enabled. If it is unavailable, open an issue asking for a private contact channel without including exploit details, credentials or personal data.

Never post GarlicSaves worker keys, account IDs, pairing files, decrypted saves, session data or unredacted logs. Use synthetic fixtures for reproduction. Updates are manual; verify release provenance and checksums before installing.

During PS5 transfers, temporary network listeners may bind to multiple interfaces. Only use a trusted private network and never forward the transfer ports to the internet. Prefer firewall rules limited to the selected console or private subnet. See [the security review](docs/SECURITY_REVIEW.md) for the status of the automated findings.
