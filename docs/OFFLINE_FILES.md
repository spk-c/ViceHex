# Offline file workspace (experimental)

Open /offline.html for advanced file tools in the normal local ViceHex server, or launch `python engine/main.py --offline --open` (default: http://127.0.0.1:7284). The offline-only server forcibly binds to loopback, does not load GarlicSaves credentials, and refuses every console endpoint. Import a JSAV or ASAV into the full visual editor (Overview, Money, Ammo, Stats, Completion, World, All stats, Save data, Trophies). A single local save is held in RAM; download the verified copy before closing or replacing it. No sign-in, pairing or network service is required. This workspace is loopback-only even if the console editor is served on the LAN. Select or drop an **inner** ASAV or JSAV file; decoded JSON is recognized for inspection only. An outer PS5 save image (sdimg), a backup ZIP or PS5 Data Transfer container is not supported.

Keep a spare original save. The browser never overwrites it, and offers a separate backup download. Every output is checked against the existing JSAV parser; ASAV output is additionally decrypted again and compared byte-for-byte with the edited JSAV. Export the verification report to retain original and output SHA-256 values. The workflow never writes to the console. Only game-side testing can establish whether a particular save is accepted.

## Optional ASAV codec

The external [alfizari GTA-6-Save-decrypt](https://github.com/alfizari/GTA-6-Save-decrypt/tree/ea3b8f4b83cd50c49c253016258994c5e912d7a9) repository does not include an explicit license at the pinned revision. ViceHex neither redistributes nor downloads it automatically. If you have obtained the script legitimately and reviewed it, configure the local path before launching ViceHex:

PowerShell: `$env:VICEHEX_ASAV_CODEC = 'C:\path\to\gta6_save_tool.py'`

Linux/macOS: `export VICEHEX_ASAV_CODEC=/path/to/gta6_save_tool.py`

Only the exact SHA-256 documented in engine/offline_save.py is accepted. JSAV editing works without this component. ASAV support covers version 1, kind 1, storage mode 3, with the original ASAV as the encryption template. The outer PS5 container and transfer-key services remain separate.

## CLI (including portable Python environments)

    python engine/offline_save.py inspect original.jsav
    python engine/offline_save.py edit-copy original.jsav new.jsav edits.json
    python engine/offline_save.py --codec /path/to/gta6_save_tool.py edit-copy SARC0001 SARC0001.edited edits.json

The CLI creates a new file exclusively and refuses to overwrite an existing destination. Use the existing savedit schema, e.g. {"world":{"health":250,"armour":"full"}}. Money and ammunition have direct numeric controls and health/armour and cheats have presets; the remaining supported savedit edit categories are available as JSON. The dedicated offline-only service integrates the existing visual editor tabs. The advanced file tools remain available for standalone inspection and JSON-driven edits. For Android/Termux, install Python and run these source CLI commands from the extracted repository; the CLI does not require the desktop application or PS5 transfer dependencies. Android itself has not yet been verified.

Reference: [EizoVoid's workflow](https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker). No console helper or external codec code is bundled.
