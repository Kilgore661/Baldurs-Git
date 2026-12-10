# Read-only MySQL examples

Run these scripts in Workbench after a [bulk import](../src/baldurs_git/save_state/docs/mysql-bulk-import.md). Open a script in a query tab, edit its `SET` values if needed, then use the first lightning-bolt button. The scripts read the database and set session variables.

- [Main characters and possible starts](main-character-starts.sql) groups player records by reported name, race, and session ID. A group is a candidate playthrough, and its earliest surviving save may be well after character creation.
- [Compare companions](companion-counts.sql) counts named companions in the latest save and in all surviving saves for each selected main character. It counts active and camp entries, excludes hirelings and summons, and merges the two spellings of Lae’zel.
- [Find an item](find-item.sql) searches names and internal item IDs across the latest community import for each save.
- [Find vendor stock](vendor-stock.sql) checks a list of supplied ingredient names in one snapshot. The newest community import is the default. A row with no reported vendor ordinal means the query found no matching stock. A row with a vendor ordinal and a missing name is an unresolved seller.
- [Find the save before an item was first held](before-first-possession.sql) returns the earliest recorded possession and the immediately earlier embedded save time for the selected character. Tied timestamps are retained. Supply a session ID when the same main-character name occurs in multiple games. These dates establish chronological order. See [Aelwyn’s quest tree requirement](../src/baldurs_git/history_parser/docs/quest-tree-requirement.md) for ancestry.
