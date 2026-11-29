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

## Condition and normalized-state experiments (2026-11-29)

Among the extended records, four distinct records contain the same empty payloads for tags 2, 3, 4, 8 and 9 (16, 4, 4, 4 and 4 zero bytes respectively). One repeated ID/model occurs in both a populated and an empty extended profile. This is structural evidence, not a confirmed undamaged-game-state reference. The experimental condition reset is offered only for recognized models and validated extended records with a named component in tag 8. It replaces those five blocks with the observed empty profile; tags 1, 5, 6, 7, header fields other than length, and trailer are preserved. Unknown state other than damage may be affected. It is not a proven full repair.

The first float32 in tag 5 is 1.0 in the four empty profiles and between 0.4098 and 0.8994 in the populated samples. Its meaning is unverified. A separately labeled fuel-candidate experiment sets this scalar to 1.0 only on validated extended records with observed tag-5 lengths (12, 60, 64 or 68) and an existing finite value in [0,1). This does not touch tag 6 or the fueltank component entry. The latter is not evidence of fuel quantity. The last scalar in tag 6 is another unresolved candidate; it is not editable.

Both operations require a unique record ID, matching source CRC and recognized model, and are mutually exclusive with each other and the existing light reset per record. The editor recomputes CRC and verifies complete record contents. The corpus recheck found 6 condition-reset eligible and 13 normalized-reset eligible record occurrences out of 104. One real decrypted sample for each operation was edited in memory, reparsed and compared; unrelated sections and preserved blocks were unchanged. No original saves were modified, and neither new operation has been tested in-game.

To determine semantics, use separate disposable copies of the same original, first test the condition reset on a visibly damaged vehicle, then test the normalized scalar on a vehicle with known low fuel. Do not combine experiments. Record the observed damage, fuel, and any unintended changes, then save/reload only if the result is acceptable. A controlled in-game refuel before/after pair is still needed to establish the actual fuel field.

## Follow-up console report and appearance research (2026-11-29)

The maintainer reported success after the condition-reset/fuel-candidate update. The report did not distinguish the two operations or establish save/reload persistence, so neither is individually promoted to PS5-verified.

Across the nine distinct local JSAVs, 18 vehicle model hashes were observed. The counted uint32 sequence in tag 1 was identical for repeated observations of each model. Some words have plausible component-name matches in the local hash database (rims, tyres, spoilers), but there is no controlled tuning change in this corpus and no evidence that the whole sequence represents installed upgrades. The inspector now lists these hashes without implying ownership or editability.

Tag 6 has two observed 12-byte profiles. One starts with ffffffff00000000; the other contains one of the triplets 1f1e1d, 0d0c0a or 100c08, then marker 003dc77e94 and a finite normalized scalar. The experimental RGB-like selector changes only those first three bytes, choosing another observed triplet, leaving the marker and scalar untouched. The meaning may be dirt or another appearance-related state rather than paint. It is not a verified paint editor. A recognized model, unique ID, valid CRC and complete supported framing are mandatory. Other state resets cannot be combined with this experiment per record.

Inventory SaveKeys refer to vehicle record IDs; the corresponding ItemIds are not the raw model hash at payload offset 20. A script vehicle-tracking reference was also observed. Inventory rows include parking, serial, owner, preset and other state columns. Changing only the raw model hash or copying a different model's component block is therefore not a valid vehicle swap recipe. The new read-only association inspector requires validated registered inventory rows and shows matching SaveKey links. No model-swap write path is added.

The local recheck found 13 RGB-eligible record occurrences and 29 record occurrences with validated inventory associations out of 104. An actual decoded sample was edited and reparsed in memory: CRC verified, all bytes outside the three-byte field unchanged, all unrelated sections byte-identical. No original save was modified. The comparison tool now reports component hash multiset differences, RGB-like field differences, and same-ID model changes separately. For paint/tuning validation, collect before/after saves with a single in-game paint or component change. For swaps, first establish the item/preset/record relationship with controlled vehicle acquisition or replacement. Do not equate any catalog match with an edit recipe.

## Registered vehicle references and repair-cost experiment (2026-11-29)

Nine distinct local saves show 21 inventories per save and signed as well as unsigned SaveKeys. Normalize valid signed 32-bit keys to their unsigned bit patterns when matching vehicle record IDs. Four observed model/item pairs are carbonrs / a0abd19c, penumbraff / 3a96d083, furia / 7a068821 and sfb1000 / 0881c14e. These are sample associations, not a general model-to-item conversion formula. OriginalPresets, parking, owners, properties, mod shops and other metadata can differ; the inspector shows those stored values read-only. No model swap or tuning write recipe is established.

RepairCosts is a named inventory column. The local samples include zero, 110, 610, 825, and an anomalously large value 576059957. The experimental reset only accepts the three observed small positive values, exactly one registered SaveKey association, a known observed model/item pair, validated protagonist inventories, no vehicle entries in other inventories, and the original cost and vehicle CRC/identity. It sets only that scalar to zero and verifies the entire decoded inventory and rebuilt sections. The anomalous value is deliberately not writable. This is not a physical repair and the in-game cost behavior is unconfirmed. The operation is mutually exclusive with the other state experiments on a record.

All nine eligible occurrences in the 104-record corpus were modified and verified in memory; every section outside inventory was byte-identical. No original save was changed. A console test should use a disposable copy with a nonzero repair charge, then inspect the quote, vehicle condition and save/reload behavior separately. Controlled acquisition/replacement and before/after tuning samples remain necessary for a model swap.
