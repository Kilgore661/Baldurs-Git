# Project Proposal: Baldur's Git
## Retrospective Save Game Version Control for Baldur's Gate 3

**Project status:** Proposed  
**Immediate focus:** Read-only save format investigation, starting with the quest journal

## 1. Executive Summary

Baldur's Git is a proposed version control system for Baldur's Gate 3 (BG3) save games, using Git to represent gameplay progression, branching narratives and alternative timelines.

Traditional save game management presents saves as a chronological collection of files. However, the actual progression of a role-playing game is often non-linear. Players frequently reload earlier saves, revisit decisions, explore alternative outcomes and abandon particular storylines.

The project aims to represent this progression as a branching Git repository, allowing players to navigate, compare, preserve and restore alternative gameplay histories.

The project targets existing BG3 save collections. The first development phase investigates what those files record. A retrospective importer is a later deliverable, informed by what the investigation finds.

## 2. Problem Statement

BG3's existing save management system has several limitations:

- Saves are primarily organised chronologically.
- Relationships between saves are not explicitly presented.
- Alternative gameplay timelines are difficult to identify and manage.
- Autosaves and quicksaves may overwrite historically important checkpoints.
- Comparing the game state between saves is difficult.
- Returning to alternative storylines becomes increasingly complicated as a campaign progresses.

A player's existing collection of saves may contain multiple overlapping and diverging gameplay histories. Reconstructing these histories requires more than simply sorting files by creation date.

The principal technical challenge is determining the ancestral relationship between individual save files.

## 3. Project Objectives

The project will aim to:

1. Discover and catalogue existing BG3 save files.
2. Extract relevant metadata and game-state information.
3. Identify distinct campaigns.
4. Infer historical parent-child relationships between saves.
5. Identify divergent gameplay timelines.
6. Present reconstructed histories for manual review and correction.
7. Generate a functional Git repository representing the reconstructed history.
8. Preserve original save files without modification or data loss.
9. Establish a foundation for ongoing version-controlled gameplay.

## 4. Conceptual Model

The proposed system maps established Git concepts onto BG3 gameplay.

| Git Concept | BG3 Equivalent |
|---|---|
| Repository | Campaign |
| Commit | Saved game checkpoint |
| Parent commit | Previous gameplay checkpoint |
| Branch | Alternative gameplay timeline |
| HEAD | Active repository checkpoint |
| Checkout | Restore a historical save |
| Tag | Significant gameplay milestone |
| Diff | Change in game state |
| Commit message | Description of gameplay progression |
| Remote repository | Remote backup or synchronisation |
| Detached HEAD | Exploring a historical checkpoint |

Git merges will not initially be supported, as combining divergent game states may produce inconsistent or invalid saves.

## 5. Proposed Retrospective Importer

The proposed standalone importer would transform existing BG3 save collections into Git repositories. Its design depends on which save fields can be read and what evidence they provide.

### 5.1 Save Discovery

The importer will recursively scan a user-specified save directory and identify all available `.lsv` files.

Each discovered save will be indexed using information including:

- Original filename and directory.
- File size.
- Creation and modification timestamps, where available.
- Cryptographic checksum.
- Embedded save metadata.
- Associated screenshots and supporting files.

Duplicate saves will be identified using content hashes.

### 5.2 Save File Parsing

BG3 save files are Larian package archives containing structured game-state information.

Existing parsing libraries will be evaluated to extract metadata and selected game-state information without modifying the original files.

Potential metadata fields include:

| Field | Intended Use |
|---|---|
| GameID | Campaign identification |
| GameSessionID | Gameplay session identification |
| SaveTime | Chronological ordering |
| SaveGameID | Save identification |
| SaveGameType | Save classification |
| TimePlayed | Gameplay progression |
| LeaderName | Character identification |

The availability, consistency and precise semantics of these fields must be validated against representative save files.

Additional game-state information may include character progression, quest states, story flags, inventory, companion relationships and world state.

The [QuestState investigation](../../save_state/docs/quest-state-proposal.md) is the first work within this phase. It extends the existing probe to inspect the decoded journal, tests a provisional model on a small sample of Aelwen’s saves, and records what the fields mean or leave unresolved.

### 5.3 Campaign Identification

Save files will be grouped into distinct campaigns using available campaign identifiers and supporting metadata.

This will prevent unrelated campaigns from being incorrectly combined into a single gameplay history.

Each identified campaign will normally form a separate Git repository.

### 5.4 Ancestry Reconstruction

The importer will attempt to determine the most likely parent of each save.

Chronological ordering alone is insufficient because a player may reload an earlier checkpoint and subsequently create new saves.

For example:

```text
A ── B ── C ── D       Original timeline
      \
       E ── F          Alternative timeline
```

Although saves E and F may have been created after save D, they represent a separate gameplay timeline originating from save B.

A combination of metadata and game-state evidence will be used to reconstruct these relationships.

| Evidence | Initial Importance |
|---|---|
| Campaign identity | Essential, where reliable |
| Save chronology | High |
| Explicit ancestry identifiers, if available | Very high |
| Campaign playtime | High |
| Persistent story flags | High |
| Quest progression | To be assessed after the QuestState investigation |
| Character experience | Medium–high |
| Session identifiers | Medium |
| Inventory similarity | Medium |
| Character location | Medium |
| Companion composition | Medium |
| Filename similarity | Low |

These weightings are provisional and will be refined through empirical testing.

### 5.5 Ancestry Inference Algorithm

The proposed algorithm will:

1. Group saves by campaign.
2. Establish their chronological ordering.
3. Identify plausible parent candidates for each save.
4. Evaluate compatibility between candidate parent and child states.
5. Assign relative confidence scores.
6. Detect potential timeline divergence.
7. Construct a directed, acyclic history graph.
8. Identify ambiguous or unresolved relationships.

The algorithm should distinguish between:

- Strongly supported ancestry.
- Probable ancestry.
- Ambiguous ancestry.
- Unknown ancestry.
- User-confirmed ancestry.

The system must not present inferred relationships as established facts.

Where intermediate saves have been deleted or overwritten, the graph may represent the nearest known ancestor rather than the actual immediate parent.

### 5.6 Manual History Review

Before generating the Git repository, users will be presented with the proposed history.

The review interface should allow users to:

- Inspect individual saves.
- View proposed parent-child relationships.
- Examine the evidence supporting each relationship.
- Identify low-confidence relationships.
- Change a save's assigned parent.
- Create or rename branches.
- Identify significant checkpoints.
- Confirm or reject inferred timelines.

Manual corrections will take precedence over automated inference and will be recorded separately for reproducibility.

### 5.7 Git Repository Generation

Once the reconstructed history has been reviewed, the importer will generate an actual Git repository.

Git's low-level plumbing commands, including `git commit-tree`, will allow commits to be constructed with explicitly defined parent relationships.

The importer will preserve:

- Original save file contents.
- Original filenames and relevant supporting files.
- Embedded save timestamps.
- Campaign identifiers.
- Extracted game-state metadata.
- Ancestry confidence and supporting evidence.
- User-supplied annotations.

Branch references will be created for identified gameplay timelines.

The resulting repository will be compatible with existing Git tooling.

## 6. Proposed Repository Structure

```text
BG3-Campaign/
├── .git/
├── .gitattributes
├── README.md
├── campaign.json
├── save/
│   ├── checkpoint.lsv
│   └── screenshot.webp
├── metadata/
│   ├── save.json
│   └── ancestry.json
└── state/
    ├── characters.json
    ├── companions.json
    ├── inventory.json
    ├── quests.json
    ├── decisions.json
    ├── world.json
    └── mods.json
```

Each commit will represent a complete logical snapshot of a gameplay checkpoint.

Original binary save files will be retained as the authoritative representation of the game state. Extracted JSON files will provide a supplementary, human-readable representation.

Git LFS will be evaluated for binary storage to prevent excessive growth of the standard Git object database.

Alternative storage mechanisms may also be considered if Git LFS proves unsuitable for large save collections.

## 7. Proposed Technical Architecture

| Component | Proposed Technology |
|---|---|
| Core application | Python |
| Version control | Git |
| Binary storage | Git LFS |
| Save extraction | LSLib or native Python parser |
| Metadata representation | JSON |
| Save inventory | CSV / SQLite |
| History representation | Directed acyclic graph |
| Initial visualisation | Interactive HTML |
| Future desktop interface | PySide6 / Qt |
| Future file monitoring | Watchdog |

Existing open-source projects will be evaluated before implementing custom save parsing functionality.

Potential resources include:

- Norbyte's LSLib: https://github.com/Norbyte/lslib
- BG3 Savefile Parser: https://github.com/danielsamuels/bg3-savefile-parser

The architecture should maintain a clear separation between save parsing, ancestry inference, binary storage and Git repository generation.

## 8. Save Investigation and Ancestry Proof of Concept

The initial save investigation will use a small sample from Aelwen’s campaign. Its first outputs are an extension to the read-only probe and a short findings note describing how well the provisional `QuestState` model fits the sampled journals. This establishes what the journal records and which interpretations the evidence supports.

A later ancestry proof of concept can use a representative collection of saves with known relationships if the investigation identifies promising signals.

Ideally, the collection will contain:

- A known linear progression.
- At least one known instance of reloading an earlier save.
- Multiple saves following the resulting divergence.
- A mixture of manual saves, quicksaves and autosaves.
- Known historical relationships for validating the inference algorithm.

A sample of approximately 5–10 saves is a starting point for the ancestry proof of concept.

The proof of concept will test:

1. Whether save metadata can be extracted reliably.
2. Whether campaign and session identifiers remain consistent.
3. Whether playtime reflects historical divergence.
4. Whether explicit ancestry information exists.
5. Whether game-state comparisons improve ancestry inference.
6. Whether the reconstructed graph can be represented accurately using Git.

## 9. Minimum Viable Product

The first usable release will be a command-line application.

### Proposed Commands

**Scan existing saves**

```bash
bg3git scan /path/to/Savegames/Story
```

**Reconstruct historical relationships**

```bash
bg3git infer
```

**Generate a reviewable history**

```bash
bg3git review
```

**Create the Git repository**

```bash
bg3git import --git-lfs
```

**Verify imported saves**

```bash
bg3git verify
```

### Proposed Outputs

| Output | Description |
|---|---|
| `campaigns.json` | Identified campaigns |
| `save_index.csv` | Inventory of discovered saves |
| `inferred_history.json` | Proposed ancestry relationships |
| `history.html` | Interactive history visualisation |
| `overrides.json` | User-confirmed ancestry corrections |
| `import_report.json` | Import results and verification |
| Git repository | Reconstructed campaign history |

These commands and outputs represent the proposed interface rather than an existing implementation.

## 10. Development Roadmap

| Phase | Deliverable |
|---|---|
| 1 | Read-only save format investigation and metadata extraction, starting with QuestState |
| 2 | Save inventory and campaign identification |
| 3 | Historical ancestry inference |
| 4 | Graph visualisation and manual correction |
| 5 | Git repository generation and verification |
| 6 | Save restoration and branch checkout |
| 7 | Automatic monitoring of new saves |
| 8 | Semantic game-state comparisons |
| 9 | Desktop graphical interface |
| 10 | Automatic in-game branch detection |

Each phase should deliver independently usable functionality wherever practical.

## 11. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| No explicit parent-save identifier exists | Use multiple inference signals and manual confirmation |
| Incorrect ancestry reconstruction | Confidence scoring and review before import |
| Missing historical saves | Represent incomplete history explicitly |
| Large repository storage requirements | Evaluate Git LFS and content-addressed storage |
| Game updates change save formats | Version-aware, modular parsing |
| Modded saves contain unknown structures | Preserve original binaries and tolerate unknown fields |
| Accidental save corruption | Read-only discovery and checksum verification |
| Incorrect campaign grouping | Allow manual campaign reassignment |
| Spoilers in extracted game state | Provide configurable visibility of story information |

The most significant unresolved risk is whether sufficient information exists within historical saves to reconstruct ancestry reliably without external gameplay logs.

## 12. Acceptance Criteria

The retrospective importer will be considered successful when it can:

- Discover and catalogue all supported saves in a specified directory.
- Identify duplicate save content.
- Extract available campaign and save metadata.
- Separate independent campaigns.
- Reconstruct known branching histories within a controlled test dataset.
- Identify uncertain relationships without silently fabricating ancestry.
- Allow manual correction of the proposed history.
- Generate a valid Git repository containing the reconstructed commits and branches.
- Preserve all imported original save files byte-for-byte.
- Verify imported save contents against their original checksums.
- Complete the import without modifying the source save directory.

## 13. Future Development Opportunities

Once retrospective reconstruction has been established, the project can expand into a comprehensive gameplay version control platform.

Potential enhancements include:

- Automatic commits whenever BG3 creates a save.
- Branch creation from historical checkpoints.
- Automatic detection of loaded saves.
- Semantic diffs between gameplay states.
- Automatically generated commit messages.
- Quest progression tracking.
- Companion approval and relationship tracking.
- Character build and equipment comparisons.
- Narrative decision trees.
- Spoiler-aware campaign navigation.
- Private remote repository backups.
- Support for other games using similar save architectures.

## 14. Conclusion

Baldur's Git proposes treating a role-playing game campaign as a version-controlled history rather than a collection of unrelated save files.

The immediate priority is to establish what existing BG3 saves record, starting with the quest journal. Those findings will guide any later attempt to infer historical relationships.

By separating ancestry reconstruction from Git repository generation, the project can preserve all available saves even when their precise relationships cannot be determined automatically.

A reliable, reviewable and non-destructive import into a branching Git repository remains the broader project goal.
