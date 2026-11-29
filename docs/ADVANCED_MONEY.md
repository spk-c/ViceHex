# Advanced money research

## Experimental profiles (unreleased)

Both profiles work on decrypted story-mode JSAV copies. The web editor uses the existing backup/edit/encrypt workflow. These are new ViceHex implementations with synthetic regression tests, not claims of console validation.

### Existing bed stash

An existing registered currency row (currency_cash, slotid_currency_cash_20000) must have the observed bed-stash parent item (4030395321). A matching cash wallet has parent item 3984562790. A unique owner must have matching cash (265), checking (262) and combined (274) statistics. This implementation deliberately requires the complete checking balance rather than guessing a subset. The bank's registered rows, own box capacities and available ledger balance must agree. Ambiguous or unrecognized profiles are not writable. The cap is the higher of 20,000 and the existing balance; this is a conservative policy, not a proven game maximum. Other money values are read-only for a detected stash profile; the existing balance, checking, savings, cash, ledger and unrelated sections remain unchanged except for the stash quantity and corroborated combined statistic. No wallet or stash is created.

Public format observations: [Twiggy4K/gta-vi-save-tools, STASH-RESEARCH.md](https://github.com/Twiggy4K/gta-vi-save-tools/blob/90f54dbe63e001d80c5243e0eadd094b9c9e881d/docs/STASH-RESEARCH.md) (independent MIT-licensed research). It documents a volunteer-reported PS5 save/reload test for one stash-only sample. This is not a ViceHex hardware test. No external decoder, private runtime material or third-party saves were imported.

### Existing empty checking account

Only an already registered checking root with existing recognized, empty boxes and matching zero checking, cash and combined statistics plus zero closing ledger qualifies. Only the confirmed owning character's mirror is updated. Refuse ambiguous shared statistics, unknown/foreign boxes, inventory reserve violations, missing ledger, unsupported structures and values beyond the existing box capacities. Create currency rows using the existing inventory registration helpers, not new account roots or upgrades. Verify the resulting balance and ledger by reparsing the JSAV. Experimental money edits are isolated from other money edits and are not copied automatically to other saves.

### Bank upgrades and spendability

The [older CoreyLyu76 implementation](https://github.com/CoreyLyu76/gta6-save-editor/tree/ae577a5ae6168e04953594868f4ee1d0e3042287) reports large displayed balances by placing Family Savings boxes under checking. Later Save Garage research inherited by ViceHex documents purchases failing with these boxes and performance problems with large stack counts. Do not reintroduce these as proven spendable bank funds. Existing conservative checking limits, repair and explicitly experimental stack options are preserved. No $999 million spendability claim.

## Hardware acceptance gate

Use an owned PS5, an untouched backup and a disposable story slot. Compare decoded before/after inventory and statistics; validate encryption, load, in-game spending or stash access, save, reload, and confirm the unaffected accounts and story progress. Do not test on the only copy of a save.

## Remaining research

- Inventory: gather before/after saves for a single consumable, tool or ammo pickup. Establish item, slot, parent, registration, capacity and any mirrors before adding write support.
- Vehicles: the section 0x7e56d644 is checksum-protected and remains read-only. Determine checksum coverage and prove a no-op plus a single reversible field edit before implementing writes.
- Appearance: compare one purchase or appearance change at a time; don't infer ownership from a catalog ID alone.
- World: isolate spawn and gang-heat changes across real saves; avoid guessing coordinates, unlocks or permanent gameplay effects.

The commercial editors' advertised options are research targets, not verified evidence that their specific edit recipes are safe for ViceHex.
