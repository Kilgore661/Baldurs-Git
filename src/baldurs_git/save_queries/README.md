# Save Queries

Save Queries is a read-only player menu for the most recent dated save already imported into MySQL. **Find item** matches the full item name by default and ignores case. Prefix the search with `!` to match part of a name. Press Enter at the scope prompt to search only members of the current party, or enter the numbers of the additional scopes you want.

Results show where an item was reported. Check the in-game inventory for quantities because the parser can undercount identical items.

Choose **yes** at the effects prompt to also look for the search text within descriptions and effects in the community parser’s lookup data. For example, `!thunder` by name finds the Arrow of Roaring Thunder. Including effects can also find the Gloves of Belligerent Skies and show the matching effect. Use `--effects-data` or `BG3_EFFECTS_JSON` to point to a different copy of `effects.json`.

From the repository root in PowerShell:

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
python -m baldurs_git.save_queries
```

The command uses the same local server and MySQL login path as the [bulk importer](../save_state/docs/mysql-bulk-import.md). It uses the data already in MySQL.

- **Current party** and **companions in camp** use the parser’s reported carried, equipped, and undetermined items.
- **Traveller’s Chest** uses the reported chest list. If that list is unavailable, the app says so.
- **Vendors** shows stock leads based on position and a saved trader flag. When available, it includes the area with the coordinates. See the [trader inventory requirement](docs/trader-inventory.md) for the evidence needed to confirm stock and trading availability.
- **Corpses** and **world containers** show possible inventory matches based on the item's exact saved position and region. The prototype recognises common container types such as chests, barrels and crates.
- **Loose in the world** shows possible loose items with a saved map position and no recognised holder at that position. See [Finding items by saved position](docs/location-based-containment.md) for how these searches work.
- **Living NPCs** remains unavailable.

Location results show the named zone within the region when the saved data identifies it.
