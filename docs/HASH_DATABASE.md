# Local hash database

Source: https://github.com/NotHGM/gta6-hash-database
Snapshot: 1c016f4aaf07d3b1f4e02e4bc876e181dd86dc6b

Install/update explicitly with Git into data/hash-database. This is a gitignored local checkout; no data is bundled or uploaded. Preserve its LICENSE, CITATION.cff, third_party/LICENSES.md and GPL subdirectory. Some upstream datasets are unlicensed or all rights reserved; do not redistribute them without reviewing permissions.

Research Lab: scripts/research_lab.bat. Search by hash or name, compare a selected decrypted JSAV with the database, or show Godmode/Police candidates. All lookups run offline. Search results retain source, table, confidence and evidence. Community collisions are hypotheses only. Native IDs are runtime functions, not save keys. No candidate is automatically written into savekeys.py.

CLI (Python 3.11):

    py -3.11 engine/hash_database.py lookup CDCC399F
    py -3.11 engine/hash_database.py search invincible --category natives
    py -3.11 engine/hash_database.py focus
    py -3.11 engine/hash_database.py --output data/hash-report.json analyze PATH_TO_JSAV

Reports from the 2026-11-29 session: data/research/20261129-153708/hash-database-matches.json and hash-database-focus.json. No save files were changed.
