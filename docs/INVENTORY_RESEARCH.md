# Inventory research (current source)

## Experimental missing ammunition

ViceHex can offer a missing pistol, revolver, SMG or shotgun ammunition row only if both protagonists' inventories pass the existing strict guns inventory validation. The receiving character must own a matching weapon registered under its weapon container. The other protagonist must already have exactly one corresponding, unequipped, registered ammunition row beneath its character root, within the known ordinary ammunition capacity. The receiver must not already have that item in its main list.

The editor exposes a separate "Add missing ammo" section in the Inventory tab. Zero is a no-op; the game's existing full-load figures limit the amount. The insertion reuses the established main-list and Items registration helpers, keeps the 300-entry reserve and verifies the entire parsed inventory against the predicted single-row append. Weapon ownership, history, other inventories and unrelated JSAV sections are preserved. Missing rows are never included in refill-all or copied to other saves automatically.

This is a new ViceHex edit path with synthetic regression tests, not a console-tested feature. Other ammunition types, arbitrary new items and missing weapon roots are not created. Use a disposable story slot, retain a clean backup, and verify load, inventory display, use and save/reload on an owned PS5.

## Inventory contents

The read-only inventory report lists registered consumables, tools, garments and vehicles, grouped by protagonist. It includes the saved quantity, known name where available, item/slot hashes and inventory space after the safety reserve. Unknown vehicle IDs remain visible as hashes. An incompatible or damaged inventory is not interpreted. Counts reflect rows, not necessarily independently usable items or ownership unlocks.

Item names are from the existing project catalog. Their presence does not establish a safe write recipe. Vehicle record checksums, consumable capacities, garment ownership/appearance dependencies and tool registrations need reproducible before/after saves before write support is added.

The report is exposed through the existing GET /api/slot detail response as an inventory object; no new write endpoint is provided. Existing POST ammo edits use negative item-hash identifiers for virtual missing rows, which the backend revalidates against the source save before inserting them.

## Consumables and tools follow-up (2026-11-29)

Nine distinct local decoded JSAVs yielded 44 observed consumable/tool names. Pocket consumables were registered under the character root with slot dfb35a06. Other observed food/drink entries used slot d140c7b7 below parent item 7b3e590a. Tools were single-quantity rows under the root with slot c4de1c03.

The experimental editor permits existing pocket quantities for Bull Shark (2), cigarettes (40), cigars (3), pills (4), vape (3), plus Lavazas beer, candy bar 001 and Quads chips (2 each) in their observed container/slot. These are maximum observed saved quantities, NOT proven game capacities. Existing entries cannot be removed or set to zero. Missing pocket items and parachute (quantity 1) can only be appended when a unique registered, unequipped leaf entry is already present in the other protagonist's inventory, using the observed slot and root. No other tools, missing foods or arbitrary catalog entries are added. Duplicate/ambiguous entries, unsupported layouts, stale identity and out-of-range quantities are refused. The existing inventory registration helpers are used for additions; the entire parsed inventory is compared with the predicted result. The generic inventory view remains read-only. Cross-save copy excludes these edits.

Local in-memory tests across nine saves verified 72 existing quantity changes and 22 missing pocket item additions; all unrelated JSAV sections remained unchanged. No real sample had an eligible missing parachute with a donor; parachute addition is synthetic-tested only. No originals were changed. None of these edits has been validated in-game. Use disposable story copies to verify usable item counts, consumption and save/reload persistence before promoting these experimental options.
