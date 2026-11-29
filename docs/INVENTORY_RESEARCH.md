# Inventory research (current source)

## Experimental missing ammunition

ViceHex can offer a missing pistol, revolver, SMG or shotgun ammunition row only if both protagonists' inventories pass the existing strict guns inventory validation. The receiving character must own a matching weapon registered under its weapon container. The other protagonist must already have exactly one corresponding, unequipped, registered ammunition row beneath its character root, within the known ordinary ammunition capacity. The receiver must not already have that item in its main list.

The editor exposes a separate "Add missing ammo" section in the Inventory tab. Zero is a no-op; the game's existing full-load figures limit the amount. The insertion reuses the established main-list and Items registration helpers, keeps the 300-entry reserve and verifies the entire parsed inventory against the predicted single-row append. Weapon ownership, history, other inventories and unrelated JSAV sections are preserved. Missing rows are never included in refill-all or copied to other saves automatically.

This is a new ViceHex edit path with synthetic regression tests, not a console-tested feature. Other ammunition types, arbitrary new items and missing weapon roots are not created. Use a disposable story slot, retain a clean backup, and verify load, inventory display, use and save/reload on an owned PS5.

## Inventory contents

The read-only inventory report lists registered consumables, tools, garments and vehicles, grouped by protagonist. It includes the saved quantity, known name where available, item/slot hashes and inventory space after the safety reserve. Unknown vehicle IDs remain visible as hashes. An incompatible or damaged inventory is not interpreted. Counts reflect rows, not necessarily independently usable items or ownership unlocks.

Item names are from the existing project catalog. Their presence does not establish a safe write recipe. Vehicle record checksums, consumable capacities, garment ownership/appearance dependencies and tool registrations need reproducible before/after saves before write support is added.

The report is exposed through the existing GET /api/slot detail response as an inventory object; no new write endpoint is provided. Existing POST ammo edits use negative item-hash identifiers for virtual missing rows, which the backend revalidates against the source save before inserting them.
