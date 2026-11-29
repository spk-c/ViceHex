## ViceHex 1.37.1 ? Audit and offline workspace update (preview)

- Full visual editor for locally exported inner JSAV and ASAV story saves.
- Launch with `--offline` for a loopback-only workspace at http://127.0.0.1:7284. No GarlicSaves login or console transfer is used.
- Verified original backup and edited copy downloads; advanced file tools and CLI.
- Optional ASAV codec supplied separately (see docs/OFFLINE_FILES.md); no external codec or console helper is redistributed.
- JSON scanner and download hardening.
- Offline desktop launchers and verified ASAV extract/repack workflow (external pinned codec required).
- Experimental missing ammunition and read-only registered inventory inspector.
- Native package smoke checks for the isolated offline service.
- Multi-save offline workspace, verified archive exports and read-only ASAV/JSAV comparison.
- Experimental CRC-verified vehicle license-plate editing on recognized layouts.
- Audit fixes for IPv6, signing, save-container validation, transfer framing and local import recovery. See docs/SAVE_RECOVERY.md.
- Includes the new compact editor layout and experimental existing bed-stash / empty-bank edits from main (synthetic tests; not verified on PS5).

This is a preview, not a fully offline PS5 transfer solution. Outer PS5 containers and transfer keys remain separate; no real original ASAV or PS5 restore has been verified. Android/Termux remains untested. Keep original backups and download edited copies before closing the RAM-only workspace.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage).
ViceHex is a modified version of Save Garage, not the official Save Garage. Modified by ViceHex on 2026-11-29. See LICENSE, NOTICE and CREDITS.md.
