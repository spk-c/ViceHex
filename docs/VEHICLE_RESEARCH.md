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
