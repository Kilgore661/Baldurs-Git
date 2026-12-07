# Baldur’s Git handoff

Save State now imports a collection into MySQL, and the first questions about characters, companions, items, and vendor stock can be answered with SQL. The next conversation starts with [the save forest requirement](src/baldurs_git/history_parser/docs/save-forest-requirement.md).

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

## Next conversation

Develop the History Parser requirement for reconstructing a forest from a collection of saves. Start with one controlled reload and test which already-parsed fields distinguish it from ordinary play. Keep uncertainty explicit when there are several plausible parents. The [Clue Compiler proposal](src/baldurs_git/clue_compiler/docs/proposal.md) remains a separate use of shared save data.
