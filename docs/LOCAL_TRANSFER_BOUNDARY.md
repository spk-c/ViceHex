# Local transfer boundary and next validation steps

ViceHex supports offline editing of the inner JSAV and optional ASAV, not offline decryption of the outer PS5 save image. Treat these as separate layers.

| Layer | Current implementation | Local status |
|---|---|---|
| JSAV parsing/editing | engine/savedit.py, engine/local_analysis.py | Local |
| ASAV inner wrapping | engine/offline_save.py with optional separately supplied pinned codec | Local with codec; synthetic envelope tests |
| Save library manifests/payload storage | vendor/poc/dt_layout.py, dt_local_saves.py | Local file management |
| Console Data Transfer pairing/session | engine/app.py and vendor/poc transfer modules | Still uses existing key-service integration |
| Outer save image decrypt/encrypt and account binding | engine/garlic.py and console workflow | External service; not implemented locally |

Read-only inspection: `python engine/offline_save.py probe PATH` detects JSAV, ASAV, JSON and ZIP, and reports a SHA-256. An opaque-v2-candidate label is only a prefix and size-alignment heuristic, not evidence that the file is decrypted, structurally valid, or writable. No extraction, key handling, or console access is performed.

Next evidence required: a corresponding original inner ASAV and its authorized export; verify the identity of the outer container format and its integrity fields on controlled own-save fixtures; establish whether an authorized local console interface can export and restore those saves. The current CLI must not describe a reconstructed inner ASAV as a fully transferable PS5 image.

For Android/Termux, the source CLI is Python-only for JSAV; native packaging and Android-specific filesystem behavior are not tested. No external codec code is bundled; obtain permission or an appropriately licensed implementation before redistribution.

For Godmode/Never Wanted, existing ScriptLaw observations do not establish persistent cheat flags. Use controlled own-story-save comparisons from different in-game states rather than speculative mutations. The local inspector remains read-only. No real PS5 restore has been verified.
