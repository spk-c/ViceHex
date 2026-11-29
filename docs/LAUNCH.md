# Public launch checklist

## Repository metadata

**Description:** Free GTA VI (GTA 6) PS5 story-mode save editor — edit money, weapons, stats, cheats and progress without jailbreak. Windows, Linux, macOS.

**Website:** https://github.com/spk-c/ViceHex/releases

**Topics:** gta-vi, gta6, gta-6, grand-theft-auto-vi, ps5, playstation-5, save-editor, savegame-editor, game-save-editor, gta-save-editor, story-mode, no-jailbreak, savegame, jsav, modding, reverse-engineering, python, windows, linux, macos

In the repository's About settings, add the description, website and topics. Alternatively, with an authenticated GitHub CLI account that has admin access:

```sh
gh repo edit spk-c/ViceHex --description "Free GTA VI (GTA 6) PS5 story-mode save editor - edit money, weapons, stats, cheats and progress without jailbreak. Windows, Linux, macOS." --homepage "https://github.com/spk-c/ViceHex/releases" --add-topic "gta-vi,gta6,gta-6,grand-theft-auto-vi,ps5,playstation-5,save-editor,savegame-editor,game-save-editor,gta-save-editor,story-mode,no-jailbreak,savegame,jsav,modding,reverse-engineering,python,windows,linux,macos"
```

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

Lead with the actual benefit: GTA VI PS5 story-mode save editing without jailbreak. Link to the repository and release, explain the GarlicSaves requirement, and mention preview status. Share a short demonstration in relevant communities where self-promotion is permitted. Answer questions and report limitations accurately.

Suggested title: **ViceHex: open-source GTA VI PS5 story-mode save editor (no jailbreak)**

Avoid claims of permanent god mode, full offline PS5 decryption, GTA Online support, or guaranteed compatibility. Encourage genuine stars and feedback; never buy stars or use coordinated fake engagement.

## Prepared launch assets

- `assets/demo.gif`: animated demo of the real editor with synthetic API responses. No real PS5 is connected.
- `assets/social-preview.png`: upload this 1280 × 640 PNG in Settings → General → Social preview.
- `website/`: static SEO landing page; build using `python tools/build_website.py`.
- `.github/workflows/pages.yml`: manually deploy after the repository is public and Pages is configured. Keep the repository private until explicitly approved.
- After Pages is successfully deployed, change the About website URL to `https://spk-c.github.io/ViceHex/`.
