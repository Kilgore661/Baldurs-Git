# Import one save into MySQL

The importer uses the existing LSLib installation to list every archive member and prepares a SQL script for MySQL 8.0. Save data stays local. The script creates the `baldurs_git` database and inserts one import run. It does not require a MySQL password until you apply the script.

From the repository root, after [setting up the probes](../../../../README.md#running-the-probes), run:

```powershell
python -m baldurs_git.save_state.mysql_import 'C:\path\to\save.lsv' --output reports/save-import.sql
```

In Workbench, connect to your local server, open a blank query tab, and choose **File → Open SQL Script**. Open the generated file and use the first lightning-bolt button to execute the whole script. On the Windows machine used for testing, **File → Run SQL Script** failed with a temporary-file lock, while executing from the editor succeeded. The script also works with the `mysql` command-line client. Use an authenticated connection and configure the client to stop on the first error. The script creates the schema before starting the transaction for the save.

The schema records the source path and content hash, every member's path and reported size, and a result for each member. It projects `meta.lsf` attributes and ordered journal progress, steps and categories into relational tables. `save_info.fields` holds the parsed `SaveInfo.json` document. `party_members` and `party_member_classes` expose its active-party summary, including level, XP, subregion and position. The party ordinals refer to array positions in this one save.

On Windows with PowerShell 7.4 or newer and the matching `LSLib.dll`, the importer also reads a standalone `StorySave.bin`. `story_databases` lists the Osiris databases by native index, including empty databases. `story_facts` stores their ordered facts as typed column arrays. These preserve the reader's values and type IDs without assigning gameplay meanings to them. `story_decodes` records the Osiris version or explains why that reader could not run. Story data embedded in another member still needs its own import path.

Reimporting the same file reuses its save identity and creates a new import run so old projections remain inspectable. To populate the new tables for a previously imported save, generate a fresh script from the original `.lsv` and run it.

## Include the community parser’s report

Use an existing [bg3-savefile-parser checkout](save-contents-guide.md#available-readers) and its Python dependencies. Pass the directory containing `bg3parser/` and, if necessary, the directory where its dependencies are installed:

```powershell
python -m baldurs_git.save_state.mysql_import 'C:\path\to\save.lsv' --output reports/save-with-community.sql `
  --community-parser-dir .tools/inventory-check-7f213c `
  --community-deps-dir .tools/inventory-check-7f213c-deps
```

This runs the existing CLI with `--all --all-spells --json` against a temporary copy of the same save. The importer enables the checkout's bundled `data/gamedata.json` for name lookup when present. An explicit `BG3_GAMEDATA_JSON` takes precedence. Add `--community-inspect PATTERN` to include optional item diagnostics. The importer stores the report's own source label as returned. Use `save_files` for the original file path.

`community_reports` holds one report per import run, the options, and a SHA-256 fingerprint of the parser's Python sources, its `data/` JSON files, and any selected name lookup file. `community_collections` records the exact path and entry count of each array, including empty arrays. `community_entries` holds one ordered row per array element. The report header and entry rows retain all other JSON fields. Use collection IDs in ascending order when reconstructing the report so each parent array exists before its children. A null or missing section stays null or missing.

The relational views expose the parser's report without conflating its identifications with those from LSLib:

- `community_save_summary` shows save metadata. The collection view includes mods and recipes.
- `community_characters` shows active and camp character entries. `community_character_details` exposes their classes, equipment, spells, feats, resources, reactions and other reported lists.
- `community_vendors` and `community_item_observations` show vendor stock, character item lists, chest contents and the reported level item totals. These are reported observations and counts, with no inferred item-instance IDs.
- `community_quest_story_entries` exposes quest, flag and story lists. Use `community_reports.report_header` for summary values, including the parser's total global flag count when the emitted list is capped.

For example, this reads the imported character summary:

```sql
SELECT display_name, race, character_level, location, at_camp
FROM baldurs_git.community_characters
WHERE run_id = (SELECT MAX(run_id) FROM baldurs_git.community_reports)
ORDER BY character_ordinal;
```

## Query the inventory tables

Community imports also populate `reported_characters`, `reported_vendors`, `item_types` and `item_observations`. A character or vendor ordinal identifies a row within one report. An item type is the reported pair of stats ID and template GUID when either identifier is present. Observations keep the reported label, scope, quantity and slot. An observation can have an unidentified type or an unnamed vendor. Grouped stock and level counts remain counts.

To look up a reported holder in the latest community import:

```sql
USE baldurs_git;

SELECT c.display_name AS holder, o.display_name AS item, o.scope, o.quantity
FROM item_observations AS o
JOIN reported_characters AS c USING (run_id, character_ordinal)
LEFT JOIN item_types AS t USING (item_type_id)
WHERE o.run_id = (SELECT MAX(run_id) FROM community_reports)
  AND (LOWER(o.display_name) LIKE '%golem%bell%'
       OR LOWER(t.stats_id) LIKE '%golem%bell%');
```

To find vendors for a supplied list of ingredients, use the names as the input relation. The left joins also show ingredients absent from the reported vendor stock:

```sql
WITH wanted AS (
    SELECT 'First ingredient name' AS ingredient
    UNION ALL SELECT 'Second ingredient name'
)
SELECT w.ingredient, v.display_name AS vendor, v.vendor_ordinal, v.template_guid, o.quantity
FROM wanted AS w
LEFT JOIN item_observations AS o
    ON o.display_name = w.ingredient
   AND o.scope = 'vendor_stock'
   AND o.run_id = (SELECT MAX(run_id) FROM community_reports)
LEFT JOIN reported_vendors AS v USING (run_id, vendor_ordinal)
ORDER BY w.ingredient, v.display_name;
```

The existing parser reports unlocked recipe identifiers when it can read them. Its bundled lookup data names items and exposes descriptions and effects, and does not provide a structured recipe-to-ingredient relation. Use known ingredient names for the stock query.

## Inspect archive coverage

Inspect the latest import in a query tab:

```sql
SELECT archive_path, decode_status, payload_format, payload_bytes, diagnostic,
       osiris_version, story_diagnostic
FROM baldurs_git.import_coverage
WHERE run_id = (SELECT MAX(run_id) FROM baldurs_git.import_runs)
ORDER BY member_ordinal;
```

- `decoded` means LSLib converted the LSF envelope to LSX or the importer validated a JSON document. Embedded data inside a decoded member may still be opaque.
- `preserved` means the original member bytes were stored directly. For `StorySave.bin`, the coverage view reports the separate Osiris projection alongside this result.
- `failed` means a read or decode error occurred. The diagnostic explains the error and the importer retains the extracted bytes when available.

Each stored payload has a SHA-256 for the uncompressed content. To recover it, concatenate the `gzip_chunk` bytes in `chunk_ordinal` order for the same run and member, then decompress the result as gzip. The generated SQL contains save data and the original path. The repo ignores it under `reports/`.
