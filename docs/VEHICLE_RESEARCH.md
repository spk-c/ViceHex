# Vehicle format research

## Observed layout (2026-11-29)

Nine distinct local decrypted JSAV files contained 104 vehicle record occurrences, representing 34 distinct (ID, CRC, bytes) tuples. Every observed CRC matched standard unsigned CRC32 over the complete raw char_array, using Python zlib.crc32 with its default seed. The section is 0x7e56d644. Each record has id, version, crc and bytes. All observed record versions were 1.

The binary header starts with the record length, 0, 10 and 1 (little-endian uint32), followed by fields not yet understood. The uint32 at offset 20 matches known vehicle model hashes in multiple records. Model names are catalog matches, not ownership or garage-slot confirmations.

An eight-byte plate-like ASCII field follows the unique marker consisting of uint32 values 7, 8, 0. For the simple variant, the field starts 20 bytes from the end, the uint32 at offset 30 equals length minus 70, the following four bytes are ff ff ff ff, and the final four bytes are zero. Extended records have additional blocks and are read-only.

## Experimental editor

Only this simple variant, with a matching CRC32, unique record ID and marker, version 1 and an existing eight-byte ASCII field, is writable. New values are 1–8 ASCII uppercase letters, digits or spaces, with at least one letter; they are padded to eight bytes with spaces. The source record ID, CRC and displayed original value must match the edit request. Only the changed array scalars and CRC are replaced. The complete decoded record list and rebuilt vehicle section are verified after writing. Generic Save Data edits remain blocked for this section. Cross-save copy does not copy vehicle edits.

The local read-only corpus audit reported 104/104 valid CRCs and 68/68 eligible edit/revert checks in memory, with unchanged unrelated sections. The audit command reached its time limit after emitting those counts, so it did not report a clean exit. No sample save or personal vehicle information is included in the repository. Synthetic tests verify CRC, stale input, unsupported formats, duplicate IDs, offline export and restoration. A correct CRC and structural round-trip do not prove the game accepts a changed plate.

## Remaining work

Use disposable story slots and retain an untouched backup. Confirm that the edited plate loads, displays and persists after saving again on a PS5. Collect controlled before/after saves for fuel, damage, repair and tuning to identify their actual fields and any mirrors. Model swaps and new vehicle creation need verified model-specific payloads and inventory/garage references; no arbitrary binary patching or speculative writes are supported.

## Follow-up: structured vehicle blocks

All 34 distinct records parse as a 26-byte header, numbered blocks (each with uint32 tag, length, flags) and a 12-byte trailer. Two layouts are observed: tags 1 and 7 (23 distinct records) or tags 1 through 9 (11). The block flags are 1 for tags 3–5 and 0 otherwise. Tag 1 holds a count and that many uint32 words; local hash lookups resolve candidates including rims, tyres, spoilers and other components. Across repeated IDs this list stays unchanged; it is not proven to represent equipped tuning choices. Tag 7 is the eight-byte plate field. Tag 8 is a count followed by hash/float32 pairs. Known names include engine, bodyshell, fueltank and lights. These are stored component values, not verified health percentages or fuel volume.

Tag 2 contains arrays of floats in some extended records. Tags 3 and 4 can hold further component hashes or data. Tags 5 and 6 contain variable state and candidate appearance-related values; their semantics are unknown. Do not equate a normalized float with fuel or the first bytes of tag 6 with paint colours.

The editor now validates complete framing and permits plates in both known layouts, retaining the existing ASCII and CRC guards. It also exposes a separately selected experimental light reset: only already present, recognized lamp hashes in tag 8 with values within 0..4, and at least one other lamp at 4.0 in the same record. Lower existing lamp values are set to 4.0. Other entries are untouched. This observed reference is not a proven repair maximum. No whole-car repair, engine-health, fuel, paint or model replacement is claimed. The header, unknown fields, other blocks and other sections remain unchanged except the intended bytes and CRC.

Local corpus recheck: 104/104 records parsed, 100 eligible plate fields, one eligible light-reset record. One extended plate edit and one four-component light reset were verified in memory with valid CRCs and byte-identical unrelated sections. The source saves were never modified. At the time of this corpus check, no PS5 load/reload had been performed.

For controlled before/after experiments, use:
```sh
python tools/compare_vehicles.py before.jsav after.jsav
```
The read-only comparison matches unique record IDs and model hashes, reports changed byte ranges within equal-sized blocks and changed component values. It cannot write saves. To establish a field, change exactly one thing in a disposable game save, then compare the original and new decrypted JSAV. Retain private reports locally.

## Initial console validation (2026-11-29)

The ViceHex maintainer reported successful in-game results on PS5 for both the license-plate edit and experimental light-state reset. This is a user-reported console result, not an independently reproduced test. The exact vehicle models, game build, record variants and subsequent save/reload persistence were not provided. Both features retain their experimental status pending broader coverage and persistence tests. This report does not validate engine, fuel, paint, model-swap or whole-vehicle repair edits.
