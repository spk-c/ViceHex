# Character appearance research (2026-11-29)

Nine distinct local decrypted saves contain the PlayerAppearance section (0x9653b39d), with one identified entry per protagonist, 31 saved outfit slots per character, and named RPGData dirt, sweat and wetness fields. All 558 slot occurrences were parsed. A nonempty outfit slot contains included kit/state hashes; this does not establish that it is an unlocked outfit. Active and preferred slot hashes are identical across the sample corpus. ScriptOutfits and ScriptAppearanceDirector also contain related state. No safe outfit activation, haircut, makeup or garment unlock recipe is established.

The Appearance tab displays saved outfit slots, kit and state hashes, cached kit categories and garment presets, makeup kit and current dirt/sweat/wetness values. Catalog names are shown when a matching hash exists; unknown values are kept as hashes. The experimental cleaning option resets only DirtinessSkin, Dirtiness and SweatScale to zero. The current dirt values must be integer 0..2047 (conservative guard around the observed range, not a proven maximum) and sweat must be finite within 0..1. Both character identities and outfit slot references must validate; requests carry the original values and stale edits are refused. Wetness, armour, outfit data and unrelated sections remain unchanged. No cross-save copy is offered for this edit.

The original game JSON includes repeated opaque key 0x063fa3f2 in appearance data. The reader permits that known unrelated key but refuses other duplicate keys. Edits splice only the named RPGData scalar tokens without reserializing the original section, preserving the opaque duplicate fields. The decoded result and rebuilt section are verified.

All 18 character occurrences in the nine-save corpus were eligible and successfully cleaned and reparsed in memory. All outfit slots, cached kits, makeup and active/preferred references remained unchanged, as did other JSAV sections. No original saves were modified. Synthetic tests cover stale values, malformed layouts, bounds, both characters and offline export. This does not establish the visible in-game effect or persistence; an owned console/emulator test on a disposable save is still needed.

For the next phase collect separate before/after saves after changing a single outfit, purchasing one garment, changing hair or applying makeup. Compare the appearance and inventory sections as well as script mirrors before permitting writes. Keep private save data local.

## Wardrobe variants and donor import (2026-11-29)

Nine distinct local decoded JSAVs yielded 399 outfit kit occurrences with unique matching registered clothing and 329 such occurrences in inactive/non-preferred slots. The wardrobe list has seven columns (Guids, ParentGuidIndices, ItemIds, SlotIds, Quantities, EquippedFlags, WearStatusHashes). Most garments are under the existing wardrobe item (slot 3dabbfa7, parent character root); some are in lockers. The editor excludes locker items, armour, unknown/nonmatching character garments and non-leaf, duplicate or equipped rows.

The experimental Appearance / Wardrobe variants selector permits a single replacement per protagonist in an inactive and non-preferred saved outfit. Both garments must be registered quantity-one items in the same character's wardrobe, with the same recognized garment family and inventory slot, and with an identical state hash observed in another saved outfit. No duplicate kit or ambiguous known clothing slot is permitted. Only the KitName hash token changes. Other outfit data, state hashes, active/preferred slot references, script sections and inventory bytes remain unchanged. The result is reparsed and compared. The nine-save corpus offered 45 eligible kit positions; nine actual substitutions were verified in memory. In-game rendering and persistence are unverified.

An offline-only source tool can list and import one missing garment from a second compatible decrypted JSAV. Both saves must have identical MasterVersion bytes, valid appearance and registered inventory layouts. The donor garment must belong to the same protagonist, have quantity one, be unequipped with observed neutral wear hash zero, and have a matching family/slot already represented in the target wardrobe. Existing items, armour, unknown entries, locker rows and arbitrary catalog additions are refused. The target wardrobe container must exist. The allocator checks all registered GUIDs for collisions, preserves the observed signed namespace, and reserves at least 300 Items entries. One wardrobe row and one registration are appended; the parsed inventory and rebuilt section are verified. No script ownership unlock or outfit activation is claimed. Two real reference pairs were tested in RAM; all sections outside inventory were byte-identical.

List supported items without writing anything:
```sh
python tools/import_wardrobe.py target.jsav donor.jsav --character lucia
```
Then use a hash from that listing and a NEW file path:
```sh
python tools/import_wardrobe.py target.jsav donor.jsav --character lucia --item HASH_FROM_LIST --output edited.jsav
```
Neither source is overwritten. This tool is available in the source distribution, not an integrated donor-file picker in the web panel. Use a disposable story save and verify that the clothing is selectable and persists after saving/reloading before relying on it. Hairstyle, makeup, outfit activation, and arbitrary unlocks remain unimplemented.

## Local wardrobe workflow and appearance comparison

The Local files workspace now exposes the donor garment import in offline mode. Select the target inner ASAV/JSAV, a donor inner ASAV/JSAV, and the same protagonist. The list operation is read-only. Export revalidates the garment and both SHA-256 digests, preserves the target format and (for ASAV) checks its original title/slot identity and decoded round trip. It downloads a new file without editing either source or applying pending JSON edits. ASAV requires the separately supplied verified codec. No console transfer or disk path input is involved. The previous CLI remains available.

The nine local decoded saves contain 197 distinct saved/cached kit hashes. The local NotHGM hash database lookup did not identify a defensible hair, beard or makeup variant among them. All 18 MakeupKit entries have zero kit and state hashes, and WetnessHair is zero. ScriptOutfits (e20d2759) and ScriptAppearanceDirector (20c37cf5) are related sections; neither provides a verified haircut recipe in this corpus. No haircut, beard or makeup writer has been enabled.

The read-only Compare two saves view now offers PlayerAppearance, ScriptOutfits and ScriptAppearanceDirector filters. It reports per-character active/preferred slot hashes, makeup before/after, cached kit multiset changes, outfit kit multiset changes by slot ID and changed named dirt/wetness values, plus byte-identity checks for the three sections. Use an isolated before/after pair with just one haircut, beard trim or makeup change, preferably in the same free-roam location. Hash differences are evidence for research, not a proof of semantics.

Three added regression tests cover JSAV, synthetic ASAV v1/v2 round trips, rejected selections, local HTTP preview/import, stale digest rejection, offline-mode gating and appearance comparison. The four viewport browser checks exercise the preview, export selection and invalidation on character change with mocked API responses. No real ASAV import or in-game clothing availability test was performed in this phase.
