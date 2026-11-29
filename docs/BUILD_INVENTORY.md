# Release build inventory (CycloneDX)

Starting with ViceHex 1.36.2, each platform release includes three files: the desktop archive, its SHA-256 checksum, and a CycloneDX 1.6 JSON build-environment inventory (suffix .cdx.json).

The inventory records the installed Python distributions and their exact versions from the interpreter that ran PyInstaller, the Python version, source commit, package name and archive SHA-256. It includes build-only dependencies. It is not a complete binary SBOM: bundled native libraries, the Python runtime, system packages and vendored source are not exhaustively identified. See NOTICE and CREDITS.md for vendored components.

The release workflow verifies the package, its inventory and the native application before upload, then downloads and checks all platform assets before publishing.

To verify a downloaded release with the source checkout:

```sh
python tools/check_release.py PATH_TO_DOWNLOADS --version 1.36.2 --require-sbom --all
```

For version 1.36.3 and newer, add --extended to --all to require four native desktop archives plus the Windows setup executable and its checksum. The setup executable contains the same files as the Windows portable archive; its Python build inventory is the inventory accompanying that ZIP.

Omit --all for a single platform and add --smoke to test the native desktop executable. Only execute trusted release packages. A checksum or inventory is not a digital signature or a guarantee of security.
