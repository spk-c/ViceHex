# Public launch checklist

## Repository metadata

This is the current approved About metadata reference. Do not restore older PS5-only launch text, homepage URLs or topic lists. Repository metadata is managed by the owner; do not run automatic metadata changes as part of releases, documentation edits or other maintenance. Apply changes only when explicitly requested.

**Description:** Free open-source GTA VI (GTA 6) story save editor for PS5, Xbox, VIctory and Whiplash. Edit saves and convert PS5 saves to Xbox-compatible formats (preview). Windows, Linux, macOS.

**Website:** https://spk-c.github.io/ViceHex/

**Topics (20, GitHub limit):** gta-vi, gta6, gta-6, grand-theft-auto-vi, ps5, xbox, victory, whiplash, save-editor, savegame-editor, game-save-editor, gta-save-editor, save-converter, story-mode, no-jailbreak, asav, jsav, windows, linux, macos

In the repository's About settings, use the values above. Review the current settings before making a change; preserve newer owner-approved metadata. The topic list is a recommended reference, not a command to overwrite owner-selected topics.

## Before changing visibility

- [ ] Verify all three release downloads and SHA-256 files.
- [ ] Test a complete backup, edit and restore cycle on an owned PS5.
- [ ] Verify platform launch behavior, including unsigned binary warnings.
- [ ] Confirm permissions for source code, artwork and redistribution; review third-party credits.
- [ ] Review the entire Git history for sensitive data, not only the current tree.
- [ ] Add a redacted screenshot or short demo using synthetic data.
- [ ] Upload a branded social preview in repository settings (recommended 1280 × 640).
- [ ] Enable appropriate security and community settings.
- [ ] Change visibility only when the owner explicitly approves.

## Launch messaging

Lead with the actual benefit: GTA VI story-mode save editing for PS5, Xbox, VIctory and Whiplash, and PS5-to-Xbox-compatible conversion. Link to the repository and release, explain the GarlicSaves requirement for encrypted PS5 transfers and the separate local ASAV codec requirement. Mention preview status and check the actual release notes. Share a short demonstration in relevant communities where self-promotion is permitted. Answer questions and report limitations accurately.

Suggested title: **ViceHex: open-source GTA VI save editor & converter for PS5, Xbox, VIctory and Whiplash**

Avoid claims of permanent god mode, full offline PS5 decryption, GTA Online support, or guaranteed compatibility. Encourage genuine stars and feedback; never buy stars or use coordinated fake engagement.

## Prepared launch assets

- `assets/demo.gif`: animated demo of the real editor with synthetic API responses. No real PS5 is connected.
- `assets/social-preview.png`: upload this 1280 × 640 PNG in Settings → General → Social preview.
- `website/`: static SEO landing page; build using `python tools/build_website.py`.
- `.github/workflows/pages.yml`: manually deploy after the repository is public and Pages is configured. Keep the repository private until explicitly approved.
- Use the project website `https://spk-c.github.io/ViceHex/` as the About URL. Do not replace it with a release link during release maintenance.
