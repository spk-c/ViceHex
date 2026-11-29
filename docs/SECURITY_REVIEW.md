# Security review

## CodeQL baseline (2026-11-29)

The first Python and JavaScript CodeQL scans completed successfully. GitHub reported ten open findings: three static path findings and one HTTP header finding in the editor service, and six wildcard-bind findings in vendored PS5 transfer/discovery modules.

The local HTTP service now maps request paths to an allowlist of installed UI resources, built independently of request input. MIME values come from a fixed table. Backup files and unrelated root-level JSON files are not served. The existing loopback, Host and Origin guards remain unchanged.

Wildcard listener findings need hardware validation before changing the transfer protocol:

- Discovery uses UDP broadcasts and temporary listening sockets.
- Pairing checks the selected console's IPv4 address before responding or accepting its request.
- Upload uses short-lived TCP and UDP listeners for the PS5 data transfer. The IPv6 data channel and macOS wildcard binding have compatibility requirements. Do not assume a console's IPv6 address equals its IPv4 address.
- Keep the transfer on a trusted private network, restrict firewall access to the console/local subnet where possible, and never forward the transfer ports to the internet.
- These six findings are not being dismissed or claimed fixed without testing. Review peer restrictions and IPv6 compatibility on an owned PS5.

The follow-up CodeQL scan of commit d52e212 completed successfully: the four web-server findings are no longer open; the six medium-severity network-listener findings remain. No alerts were manually dismissed.

CodeQL completion alone is not evidence that the project is vulnerability-free. See the [security policy](../SECURITY.md) for private reporting.
