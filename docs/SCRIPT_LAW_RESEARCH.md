# ScriptLaw research (2026-11-29)

Read-only analysis of decrypted story saves. Four files (three originals and modified autosave) have an identical 270-byte ScriptLaw section. All five scalar leaves are hexadecimal identifiers equal to zero. This does not establish a current wanted level or permanent police immunity.

CDCC399F exactly matches the case-sensitive JOAAT of PrecinctName. Source: sixng via data/community-gpl/hashes.tsv, GTA6 hash database commit 1c016f4aaf07d3b1f4e02e4bc876e181dd86dc6b. The save-specific table does not name this key. Context alongside GameShapeName makes the candidate plausible but unverified. 9E9B78E2 and 67829226 remain unnamed. 2B1468F0 is a boolean in PlayerPed and is true in all four copies; it is not verified as invincibility.

## Controlled collection

Use distinct manual slots in story mode, outside missions, with the same character and as similar location/time as practical. Save A in normal free roam; B after a wanted encounter has ended; C after a different regional heat encounter has ended; D after heat dissipates. If the game refuses a save during a chase, do not force it. Download and preserve the original decrypted files from each session. Record the observed heat / wanted status at the time of saving. Repeat before interpreting any differences. Avoid altering the live save or unknown identifiers. Compare with the new ScriptLaw view in Research Lab or:

    py -3.11 engine/law_research.py SAVE_A SAVE_B --output data/law-compare.json

Full report from the current session: data/research/20261129-153708/script-law-report.json. No save mutation or console upload is performed. No Never Wanted / Godmode feature is claimed.
