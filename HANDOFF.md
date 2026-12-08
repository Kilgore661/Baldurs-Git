# Baldur’s Git handoff

Save State imports a collection into MySQL. The [Save Queries prototype](src/baldurs_git/save_queries/README.md) provides a player-facing item search for the latest dated imported save. The [History Parser save forest](src/baldurs_git/history_parser/docs/save-forest-requirement.md) and [Clue Compiler](src/baldurs_git/clue_compiler/docs/proposal.md) are separate proposals that use the shared save data.

## Save Queries walkthrough

Run from the repository root in PowerShell. The CLI uses the existing MySQL login path and reads the current import.

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
python -m baldurs_git.save_queries
```

- Choose **Find item**. Enter `Potion of Greater Healing` for an exact name or `!healing` for a partial name. Matching ignores case. The separate effects prompt opts into searching descriptions and effects as well.
- The default scope is the current party. Companions in camp, the Traveller’s Chest, vendors, corpses, world containers, and loose world items are opt-in. The menu marks living NPCs unavailable. Results prefix each line with `> ` and omit quantities because the parser can undercount stacks.
- Vendor results are leads based on position and a saved trader flag. Corpse and container results use an exact three-coordinate match in the same region. Loose-item leads require a map position with no recognised holder at that point. A localized zone name appears when the save provides a known subregion ID for the relevant record or an active party member recorded at the same position in the same region.
- Read-only smoke checks against Nightsong covered both name search modes and location searches. A partial search for `!arrow` reported an Arrow of Acid possibly in a chest at X -113, Y -3 in the Shadow-Cursed Lands region. The party’s saved subregion resolves to Gauntlet of Shar. Checking the leads against the in-game inventories remains open.

## Open Save Queries work

- Validate the position rule with a controlled save containing one item in a chest and another on or beside it. Check known chest and corpse contents for missed matches. [Location-based containment](src/baldurs_git/save_queries/docs/location-based-containment.md)
- Work out when the existing parsers can recover the item-to-container and container-to-holder links. Confirm how to distinguish merchandise from ordinary inventory and whether a trader is available in that save. Quartermaster Talli and the Astral Plane corpses are useful regression cases. Larian’s Osiris API documents how the running game generates stock and checks trading availability. The project still reads saved snapshots through the existing parsers. [Trader inventory requirement](src/baldurs_git/save_queries/docs/trader-inventory.md)
- Continue reviewing the prototype with actual player questions. Before building a broader app, use the [README’s spoiler examples](README.md#spoilers-and-direct-database-access) to work through use cases, evidence requirements, and how much each query should reveal.

## What works

- The [bulk importer](src/baldurs_git/save_state/docs/mysql-bulk-import.md) loads existing saves one at a time. It skips known checksums in update mode and can recreate the database in rebuild mode.
- The [MySQL schema](src/baldurs_git/save_state/docs/mysql-data-model.md) retains the parsers' observations, with relational tables for character, vendor, and item data and a separate quest journal projection.
- The [example SQL](examples/README.md) reproduces the questions we tried. Two characters used the name Tav and differ in race and session ID. The first Aelwen save that records someone carrying the Summon Golem Bell follows a save where the bell appears only in the level item list. The pair gives a chronological interval.

## Observed coverage

In the 7 December 2026 check, all 192 local saves matched imported rows by SHA-256, and all 192 had item observations. These counts describe that import, rather than a requirement for another collection.

- The separate Osiris projection recorded a Windows file-not-found error in all 192 runs. The bulk importer invokes `pwsh` by name, so checking its availability in the shell that launched the import is the first diagnostic. The stored error alone does not identify the missing executable or file. The archived story bytes were retained.
- The community parser marked 75 quest summaries as failed. Its quest summary is independent of the LSLib quest journal projection. Inspect the relevant coverage and journal rows before treating an empty result as absence.
- One preview image failed to extract. The stored member name contains a replacement character where the expected filename has an accent.
- Vendor observations can be searched, but vendor names were unresolved in the sample used to verify the inventory schema. The parsers do not provide structured potion recipes with ingredient lists. Supply ingredient names to the vendor query.

## History Parser next step

Develop the History Parser requirement for reconstructing a forest from a collection of saves. Start with one controlled reload and test which already-parsed fields distinguish it from ordinary play. Keep uncertainty explicit when there are several plausible parents. The [Clue Compiler proposal](src/baldurs_git/clue_compiler/docs/proposal.md) remains a separate use of shared save data.
