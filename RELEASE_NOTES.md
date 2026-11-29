## ViceHex 1.38.0 - PS5, Xbox, VIctory and Whiplash save tools (Public Beta)

### New local save workflows

- Edit exported Xbox-format ASAV v2 story saves in the offline editor with the optional, separately supplied SHA-256-pinned codec.
- Detect local VIctory profiles and import both native profile ZIPs and complete title-directory backups (7952987A/), including compatible Whiplash backups.
- Preserve other save slots and profile storage, omit crash logs and diagnostic files, and create a verified original ZIP backup before exporting a replacement.
- Convert a PS5 inner ASAV v1, supported chives.dat or decrypted JSAV into an existing compatible Xbox/VIctory destination slot. The dedicated workflow produces a complete import ZIP, preserving destination metadata and checking the decoded payload.
- Inspect and compare inner saves, export verified copies, and manage multiple files in the local workspace.

### Editor and reliability

- Experimental CRC-verified vehicle plate editing, component inspection, light-state resets, and isolated condition/fuel candidates. The latter are not confirmed as repair or refuel operations.
- Experimental missing ammunition, registered inventory inspection, existing bed stash and empty checking-account edits.
- IPv6, signing, transfer framing, malformed-save validation, download and interrupted-import recovery fixes.
- Native desktop smoke checks for the normal and offline services and wrapped ZIP recognition.

### Compatibility

A real Whiplash backup containing three story slots passed direct import, edit, re-encode and export verification, and the maintainer reported a successful practical test. The maintainer also reported successfully loading a PS5-to-VIctory converted story save in-game. General game-loading compatibility, the reverse direction and other cross-platform configurations remain experimental. No direct Xbox console/cloud transfer, GTA Online support or PS5 system-container reconstruction is provided. Encrypted PS5 console transfers still use GarlicSaves. The optional ASAV codec is not bundled. Keep untouched original backups and work on copies.

Windows x64, Linux x64 and macOS ARM64/x64 desktop previews. See docs/OFFLINE_FILES.md and docs/SAVE_RECOVERY.md.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage).
ViceHex is a modified version of Save Garage, not the official Save Garage. Modified by ViceHex on 2026-11-29. See LICENSE, NOTICE and CREDITS.md.
