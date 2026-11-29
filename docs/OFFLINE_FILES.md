# Offline file workspace (experimental)

Open /offline.html for advanced file tools in the normal local ViceHex server, or launch `python engine/main.py --offline --open` (default: http://127.0.0.1:7284). The offline-only server forcibly binds to loopback, does not load GarlicSaves credentials, and refuses every console endpoint. Import a JSAV or ASAV into the full visual editor (Overview, Money, Ammo, Stats, Completion, World, All stats, Save data, Trophies). Up to 16 local saves can be held in RAM (64 MiB per file, 256 MiB combined original + decoded data; edited outputs capped at 256 MiB). Select multiple files at once, or return to Import to append additional files. Each save has an independent draft; duplicate input bytes are refused. Download verified copies before closing the editor. No sign-in, pairing or network service is required. This workspace is loopback-only even if the console editor is served on the LAN. Select or drop an **inner** ASAV or JSAV file; decoded JSON is recognized for inspection only. An outer PS5 save image (sdimg), a backup ZIP or PS5 Data Transfer container is not supported.

Keep a spare original save. The browser never overwrites it, and offers a separate backup download. Every output is checked against the existing JSAV parser; ASAV output is additionally decrypted again and compared byte-for-byte with the edited JSAV. Export the verification report to retain original and output SHA-256 values. The workflow never writes to the console. Only game-side testing can establish whether a particular save is accepted.

## Multiple saves

Use the save selector to edit files individually, or the existing copy-edits and save-all controls to apply compatible changes across saves. All batch outputs are verified before any of the staged outputs replaces a previous workspace copy. A refusal leaves the entire previous batch state unchanged. In Export, download one file, undo one file, remove one file from the workspace, or download a ZIP containing all current copies or all originals. The ZIP contains generated numbered filenames and a manifest with the original filenames and SHA-256 digests. Reopen this ZIP from Import: each file is verified against the manifest and all saves must pass validation before any are added. Current-copy archives reopen the saved copies as new baselines, not as the old draft history; keep the original archive separately. Duplicate inputs, unexpected members, encrypted or compressed ZIP entries, and archives exceeding the workspace budget are refused without partial import. No archive member is extracted to disk. This format is an archival convenience, not a PS5-importable container.

## Read-only comparison and container classification

Open Advanced file tools, select a baseline and second inner save, then compare all sections or ScriptLaw, Inventory or Statistics. Results identify both inputs by SHA-256, count changed/unchanged sections, show a bounded sample of changed fields (up to 100 per section and 500 total), and state whether ScriptLaw is present and byte-identical. Array positions are compared, not matched by identity; reordering can cause apparent changes. The JSON report is local and can contain private save data; do not share it without review. No runtime cheat effect is inferred.

Use **Identify file type** to classify ZIP, JSON, ASAV, JSAV or an opaque candidate without decrypting an outer container. A candidate is a heuristic only, not a verified format identification.

    python engine/offline_save.py compare before.jsav after.jsav
    python engine/offline_save.py compare before.jsav after.jsav --section 138c815f

## Start directly

- Windows source: double-click `scripts/run_offline.bat`. Windows desktop package: double-click `Start ViceHex Offline.bat`; installer users can select **ViceHex Offline** in the Start menu.
- Linux source: `bash scripts/run_offline.sh`. Native Linux package: `./start-offline.sh`.
- macOS native app: `open -n -a /path/to/ViceHex.app --args --offline`.

These launchers do not download or automatically install the optional ASAV codec. Set the environment variable below before starting if you want ASAV support.

## Optional ASAV codec

The external [alfizari GTA-6-Save-decrypt](https://github.com/alfizari/GTA-6-Save-decrypt/tree/ea3b8f4b83cd50c49c253016258994c5e912d7a9) repository does not include an explicit license at the pinned revision. ViceHex neither redistributes nor downloads it automatically. If you have obtained the script legitimately and reviewed it, configure the local path before launching ViceHex:

PowerShell: `$env:VICEHEX_ASAV_CODEC = 'C:\path\to\gta6_save_tool.py'`

Linux/macOS: `export VICEHEX_ASAV_CODEC=/path/to/gta6_save_tool.py`

Only the exact SHA-256 documented in engine/offline_save.py is accepted. JSAV editing works without this component. ASAV support covers version 1, kind 1, storage mode 3, with the original ASAV as the encryption template. The outer PS5 container and transfer-key services remain separate.

## CLI (including portable Python environments)

    python engine/offline_save.py probe original_file
    python engine/offline_save.py inspect original.jsav
    python engine/offline_save.py edit-copy original.jsav new.jsav edits.json
    python engine/offline_save.py --codec /path/to/gta6_save_tool.py edit-copy SARC0001 SARC0001.edited edits.json

Extract and rebuild a local file without writing a JSON edit instruction:

    python engine/offline_save.py extract original.asav extracted.jsav
    python engine/offline_save.py repack edited.jsav original.asav edited.asav

The repack command requires the actual corresponding original inner ASAV, not merely a different save with matching sections. It refuses incompatible section layouts and verifies the rebuilt ASAV by decoding it again. It cannot establish console compatibility.

The CLI stages and verifies the output before publishing a new file exclusively. It refuses to overwrite an existing destination. The output folder must support hard links (e.g. NTFS, ext4, APFS); on unsupported filesystems export to a local folder first, then copy manually. Use the existing savedit schema, e.g. {"world":{"health":250,"armour":"full"}}. Money and ammunition have direct numeric controls and health/armour and cheats have presets; the remaining supported savedit edit categories are available as JSON. The dedicated offline-only service integrates the existing visual editor tabs. The advanced file tools remain available for standalone inspection and JSON-driven edits. For Android/Termux, install Python and run these source CLI commands from the extracted repository; the CLI does not require the desktop application or PS5 transfer dependencies. Android itself has not yet been verified.

Reference: [EizoVoid's workflow](https://github.com/Eizovoid/GTA-VI-61-CheatCodes-Unlocker). No console helper or external codec code is bundled.

See [local transfer boundary](LOCAL_TRANSFER_BOUNDARY.md) for what the outer PS5 container and key-service workflow still require.
