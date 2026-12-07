# BG3 Save Contents and Query Model

A `.lsv` is one saved checkpoint. It contains an archive of named members that describe the same saved world. Code that searches the save can open it as a single `SaveState` and run multiple queries against that instance. This guide describes the observed archive layout and proposes a logical schema for that instance. The byte-level format comes from [community reverse-engineering](https://github.com/DanFinchUK/bg3-savefile-parser/blob/9578ff7c46a1aa40c805f6b7beecf907f10fb3b8/FORMAT.md).

## Physical contents

The outer archive uses Larian's `LSPK` format. Discover members by their archive paths and record format versions where the decoder exposes them. The version 18 layout, including the member table and compression flags, is described in the [package format reference](https://github.com/DanFinchUK/bg3-savefile-parser/blob/9578ff7c46a1aa40c805f6b7beecf907f10fb3b8/FORMAT.md#1-lspk-package-format-version-18).

| Member | Format | Contents relevant to search |
|---|---|---|
| `SaveInfo.json` | JSON | Save name, game version, platform, difficulty, current level, and an active-party summary. Character entries in the sample include origin, race, class and subclass, level, XP, coordinates, and subregion. |
| `meta.lsf` | LSF | Save kind and time, leader name, save and session identifiers, and settings such as mod indicators. Some values can be empty. In the sample, `CurrentSubRegion` is empty here while party members have subregions in `SaveInfo.json`. |
| `Globals.lsf` | LSF with embedded buffers | Global records. Observed regions include `Journal`, `Characters`, `Items`, `Waypoints`, `Markers`, `QuestRewards`, and `NewAge`. The journal records quest progress, and the `NewAge` region contains an embedded `LSMF` entity-component state buffer. |
| `LevelCache/<level>.lsf` | LSF with embedded buffers | State scoped to a cached level. The current level's cache in the sample includes characters, items, triggers, surfaces, environmental state, and shroud. |
| `StorySave.bin` | Osiris binary | The scripting engine's saved databases and fact rows, along with compiled rules and other scripting data. Example tables include `DB_QuestIsAccepted`, `DB_QuestIsClosed`, and `DB_GlobalFlag`. LSLib's loader also supports a layout with embedded story data in `Globals.lsf`. [LSLib story loading code](https://github.com/Norbyte/lslib/blob/master/LSLib/LS/Save/SavegameHelpers.cs) |
| `<save name>.WebP` | WebP | Save preview image. |

The sample `Spear of Night.lsv` has ten members: the five standalone members above and five caches, `CRE_AstralPlane_E_Art`, `CRE_Main_A`, `SCL_Main_A`, `SYS_CC_I`, and `WLD_Main_A`. Its current level is `SCL_Main_A`. Use this list as an example and enumerate each input archive to determine its own coverage.

An LSF resource decodes into named nodes with typed attributes. LSLib can render these as LSX (XML). Some attributes carry binary buffers that need their own decoders. For example, the `LSMF` buffer within `Globals.lsf` stores data grouped by entity-component type, including inventory containers, inventory ownership, and character components. A decoded LSF node tree can therefore still contain opaque data. [LSF and LSMF format reference](https://github.com/DanFinchUK/bg3-savefile-parser/blob/9578ff7c46a1aa40c805f6b7beecf907f10fb3b8/FORMAT.md)

## Proposed SaveState schema

The schema can be implemented as in-memory collections or database tables. The archive catalogue and source records describe the input. The entity and fact records make the same snapshot searchable by game concepts.

| Record | Suggested fields and meaning |
|---|---|
| `Save` | `save_id` (archive SHA-256), `source_name`, `game_version`, `save_time`, and saved identifiers with their original field names. The checksum identifies this exact input. |
| `Member` | `save_id`, `archive_path`, `byte_length` with its size convention, `format`, `format_version`, and `decode_status`. Track whether a member was decoded, partly decoded, skipped, or failed. |
| `SourceRecord` | `member_id`, `locator`, `type`, and decoded value or a reference to the original bytes. A locator can be a JSON path, an LSF node path with occurrence indexes and an attribute name, an LSMF component and row, or an Osiris database ID and row ordinal. Specify the byte coordinate space when using an offset. |
| `Entity` | `entity_id` scoped to this save, `kind`, and available native IDs with their namespaces. Retain item instance identity separately from template IDs, stats IDs, and display names. An entity can link to source records from multiple members if there is evidence they refer to the same instance. |
| `Property` | `entity_id`, `name`, typed `value`, and evidence. Examples include a transform, quantity, lock state, or display name. Give a position its level context when known. |
| `Relationship` | `subject_id`, `predicate`, `object_id`, optional qualifiers, and evidence. Examples include `contained_in`, `equipped_by` with an optional slot, and `member_of_party`. A nested bag can be both an item and a container. |
| `JournalProgress` | Recorded `map_key`, `objective_id`, unlocked and visited step sequences, raw flags, and source locators. Preserve order and repeated records. Use the enclosing progress record when identifying a step because bare step IDs can recur. |
| `StoryFact` | Osiris database ID and name where available, row ordinal, typed column values, and source locator. Preserve the original row alongside any game-specific interpretation. |

For evidence, record the source locators, any external game-data references, and the method that produced the result, including its version for reproducibility. Distinguish direct reads, lookups against game definitions, and inferences. A saved field can be read exactly while its gameplay meaning remains open. Keep conflicting observations and keep source distinctions such as missing fields and empty collections. The [quest findings](quest-state-findings.md) give concrete examples of why these distinctions matter.

## Querying the snapshot

Open the archive once and reuse the decoded records for queries. The implementation can load members on demand and cache their decoded records within the snapshot. Indexes by entity kind, native ID, stats ID, location, relation, quest key, and story table support different searches without changing the model.

- **Location and party.** Query the party summary or resolved character entities. Return the saved level and coordinates, and add a display label if it resolves against game data.
- **Item possession.** Find item instances by ID and follow containment links through nested containers. Return the owner, container, or world position where supported. Specify the scope checked, such as active party, camp companions, or Traveller's Chest, and whether that scope was fully resolved.
- **Equipment.** Query `equipped_by` separately from containment or possession. A post-parsing module can consider saved item flags, equipment-granted effects, and inventory component records, plus slot definitions from game data. Keep the outcome unresolved if these signals fail to settle it. [Equipment decoding notes](https://github.com/DanFinchUK/bg3-savefile-parser/blob/9578ff7c46a1aa40c805f6b7beecf907f10fb3b8/LIMITS.md#how-equipped-vs-carried-is-determined)
- **Quest progress.** Return recorded journal steps and related Osiris facts through validated ID joins. Quest definitions can supply parent quest links, objective priorities, marker definitions, and text. Journal records establish which updates were recorded. They do not establish whether the player read or understood those updates. [Larian's journal structure](https://docs.baldursgate3.game/index.php?title=Journal_Structure_Overview)

For an existence query, return **present**, **absent within a fully checked scope**, or **unknown**. A partial decode, an unresolved join, or a coordinate-based inventory estimate can yield useful candidates with incomplete coverage. An empty result in that case leaves the existence question open. A snapshot gives state at the save point. To establish that a flag changed between saves, compare two snapshots and report the interval in which the change was observed.

## Worked example from Spear of Night

| Question | Evidence and result |
|---|---|
| Where is the party? | `SaveInfo.json` records `SHA_Temple_SUB_Library` for all four active characters. |
| Did the library secret door open? | `DB_GlobalFlag` contains `SHA_SilentLibrary_State_SecretDoorOpened` (GUID suffix omitted). The preceding `AutoSave_90` lacks that row. The recorded journal progress keys and unlocked steps match across both saves. |
| Who has the Spear of Night? | The `Globals.lsf` item record has stats ID `SHA_SharSpear`. The item name resolves through game definitions. Its saved position matches Karlach's, so the parser attributes it to her by position. Her equipped status for that item remains unresolved. |
| What is in the Traveller's Chest? | The chest is an item entity with saved coordinates. In this save the parser fell back to coordinate matching and returned 361 grouped inventory entries. The result leaves membership uncertain where item positions are stale. |

## Available readers

The [Python Save State probe](../probe_save.py) lists archive members, exports save metadata, and retains the journal as LSX with structured progress records. Outside the journal it reports global node and attribute counts. The [Osiris reader](../read_story.ps1) lists populated story databases and can export typed rows for an exact database name. The [community parser](https://github.com/DanFinchUK/bg3-savefile-parser/tree/9578ff7c46a1aa40c805f6b7beecf907f10fb3b8) adds entity, inventory, and display-name views. These readers supply inputs for the proposed schema. The shared `SaveState` and search interface described here are a design for implementation.
