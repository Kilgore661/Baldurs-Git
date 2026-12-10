# MySQL data model

A compressed `.lsv` archive contains raw data. LSLib and the community parser produce parsed data from it. The schema defines how MySQL stores those outputs. A SQL view is a named query definition, and a query result is the set of rows returned by executing a query.

| Tables | What one row represents |
| --- | --- |
| `saves`, `save_files`, `archive_members` | A distinct save identified by SHA-256, an observed path to its file, or an entry in its archive. |
| `import_runs`, `member_results`, `member_payload_chunks` | One import of a save, one member's recorded outcome, or one chunk of its compressed payload. The payload can be decoded LSX or JSON, or preserved member bytes. |
| `save_metadata`, `save_info`, `party_members`, `party_member_classes` | An LSLib metadata attribute, the save's JSON summary, an active-party entry from that summary, or one of that member's classes. |
| `quest_progress`, `quest_steps`, `quest_categories` | A journal progress record, one unlocked or visited step in its original order, or a journal category record. |
| `story_decodes`, `story_databases`, `story_facts` | An Osiris decode attempt, a reported Osiris relation, or one typed fact row. |
| `community_reports`, `community_collections`, `community_entries` | A community parser report header, an array at an exact report path, or an ordered entry in that array. Together they can reconstruct the report. |
| `reported_characters`, `reported_vendors` | A character or vendor observation keyed by its ordinal within one community report. |
| `item_types`, `item_observations` | A distinct reported stats ID and template GUID pair, or an observation of that type with its reported scope and quantity. |

Every reported character or vendor belongs to an import run. Character and vendor ordinals identify records in that run. An item observation can point to either of them, show a grouped camp chest or world count, or retain a label without a resolved type. Grouped quantities do not identify individual copies. Quest step IDs are kept with their enclosing journal records because the same ID can appear in more than one context.

`import_coverage` is the named view for inspecting archive member outcomes and the separate story decode diagnostic. The `community_*` views expose fields from community reports for convenient queries. Examples that query items across saves choose the latest community report for each distinct save so a reimport does not count the same save twice.

The database captures evidence as reported. A quest status, inventory observation, or missing section has the meaning given by its source parser. A snapshot cannot by itself establish when an item was acquired or which save led to the current checkpoint. See the [SQL examples](../../../../examples/README.md) and [Aelwyn’s quest tree requirement](../../history_parser/docs/quest-tree-requirement.md).
