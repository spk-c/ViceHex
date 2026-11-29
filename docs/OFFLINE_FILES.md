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

Only the exact SHA-256 documented in engine/offline_save.py is accepted. JSAV editing works without this component. ASAV support covers versions 1 (PS5) and 2 (Xbox/VIctory), kind 1, storage mode 3, with the original ASAV as the encryption template. The ASAV version must remain unchanged after editing. The outer PS5 container and transfer-key services remain separate.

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

## Xbox / VIctory story saves

Open the file named `0` inside the latest valid `SARC...~hash/vN/` directory in the offline editor (no extension required). A separately configured codec is still required. The advanced inspection report displays the ASAV version, platform, slot, title and size fields.

Read-only discovery, PS5 packed story extraction and standalone slot export:

    python engine/victory_save.py list
    python engine/victory_save.py list --root PATH_TO_SCID_DIRECTORY
    python engine/victory_save.py extract-chives chives.dat original-ps5.asav
    python engine/offline_save.py compare-platforms xbox.asav original-ps5.asav
    python engine/offline_save.py convert-copy xbox.asav original-ps5.asav converted-ps5.asav
    python engine/offline_save.py convert-copy original-ps5.asav original-xbox.asav converted-xbox.asav
    python engine/victory_save.py export-slot converted-xbox.asav NEW_DIRECTORY

The conversion verifies the input and destination template and re-decodes the result byte for byte. It keeps destination template metadata (including slot and title); it does not change account data or recreate a PS5 system container. The standalone CLI Xbox export creates the three verified files 0, 1 and manifest in a new directory, **not** a full VIctory import ZIP. The advanced web workspace separately offers full-profile ZIP export as described below. Do not import it as a complete profile or overwrite your live save tree. An initial PS5-to-VIctory full-profile conversion was successfully loaded in-game (maintainer-reported). Differences in game build and progress may prevent a cross-platform save from loading despite byte-level validation.

The VIctory companion-file layout is documented by [Noamb15/gta6-ps5-to-victory](https://github.com/Noamb15/gta6-ps5-to-victory) (MIT) and VIctory's XGameSave implementation. No game files, user saves, or third-party codec source are distributed by ViceHex.

### Full-profile ZIP workflow (advanced web tools)

1. Close the game. Start ViceHex in offline-only mode with the codec configured, then open `/offline.html`.
2. Click **Detect local saves** (uses the normal VIctory data path; set `VICEHEX_VICTORY_ROOT` to an explicit SCID directory when needed), or select a canonical VIctory F1 export ZIP or a complete `7952987A/` title-directory backup. Select a detected story slot and load it into the editor; optionally open the full visual editor.
3. Edit and download the inner ASAV v2. Return to the advanced tools if necessary, select the same base profile and select the edited file as the replacement.
4. Click **Back up and download full VIctory import ZIP**. ViceHex saves the exact original base ZIP in its local runtime data directory under `victory-backups/`, verifies its hash and creates a fresh ZIP with only the matching story slot changed. SettingsProfileSettings containers are deliberately omitted, matching VIctory's native export; other save/profile files are preserved. Full title backups are normalized to the native saves/storage layout; crash logs, dumps, telemetry and other files outside those directories are omitted, not extracted.
5. Copy the replacement ZIP to the game's `Saves` directory and use VIctory's native F1 > IMPORT SAVE workflow. The native importer stages the replacement for next launch and backs up the old live profile before replacing it. Keep the game closed while snapshotting; do not overwrite live files manually.

A real full-title backup containing three story slots was successfully imported, edited, re-encoded and exported in automated file-level checks. The project maintainer also reported a successful practical test. This does not establish general game-loading or cross-platform conversion compatibility.

The ZIP reader accepts canonical exports (top-level saves/storage) and full backups with a single 7952987A/ wrapper. The compressed input and retained uncompressed save data are each limited to 64 MiB, with at most 4096 entries. It rejects traversal, Windows device names, duplicates, encrypted/unsupported entries and file/directory collisions. Only existing story slots with matching section IDs can be replaced. The conversion panel accepts original destination ASAV or an extracted PS5 chives.dat template. This is a byte-verified preview, not confirmation that the game will load a converted profile. No external service is contacted by these operations.

### PS5 → VIctory converter (one-step export)

In the offline-only web workspace, open **PS5 → VIctory converter** at the top of `/offline.html#ps5-to-victory`. Close VIctory first. Select a decrypted PS5-origin JSAV (SARC file), original ASAV v1 or decrypted SLAYER1 chives.dat; then detect the local VIctory profile or select an existing canonical VIctory ZIP. Choose an existing Xbox story slot and click **Convert PS5 save & download VIctory ZIP**.

The converter uses that slot's original ASAV v2 as its template, retains its slot title and metadata, checks the section-ID schema, verifies the decoded source against the final ZIP payload byte-for-byte, preserves unrelated profile entries, and stores the original ZIP as a verified backup before returning the new ZIP. The selected slot is replaced only in the exported archive. JSAV itself has no platform identifier; supply a PS5-origin file. No PS5 outer container or Xbox console/cloud transfer is supported. A PS5-to-VIctory converted save was successfully loaded in-game in a maintainer-reported test. Reverse conversion and other game builds remain unverified.

CLI (new filenames only):

    python engine/victory_save.py ps5-to-victory ps5-save.jsav original-victory.zip SARC0015 converted.zip --backup original-backup.zip

Import the result with VIctory's native F1 > IMPORT SAVE workflow and restart the game. Keep both backups and confirm the story progress in-game.
