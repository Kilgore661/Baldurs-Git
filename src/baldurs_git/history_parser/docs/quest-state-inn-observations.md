# Quest Journal Changes Across Four Aelwen Saves

This note records three comparisons from an informal play session on 25 November 2026. The player recalls speaking to people in the inn, seeing a `!` beside a quest in the journal, and later encountering Rolan after leaving the inn. The player does not recall a journal-update pop-up and is unsure whether the `!` was already present. The checkpoints preserve the resulting state. The exact action that produced each difference remains open.

## Checkpoints

| Save | Embedded `SaveTime` (GMT) | Recorded unlocked steps |
|---|---|---:|
| `Dead End.lsv` | 00:08:13 | 398 |
| `Karlach Fixed, Astarian's scars.lsv` | 12:21:47 | 382 |
| `KF, AS, Roland.lsv` | 12:24:35 | 384 |
| `AutoSave_75.lsv` | 12:45:48 | 385 |

The comparisons use the decoded `Journal` region in `Globals.lsf`. Each step was compared both with and without its enclosing `ObjectiveID`, retaining the progress map key and step ID in both comparisons. That distinguishes a newly observed step from an existing step now stored under a different objective. The table follows the embedded save times. [Probe findings and decoder setup](../../save_state/docs/quest-state-findings.md)

## Dead End to the first manual save

Eleven `(map key, objective ID, step ID)` records appeared and 27 disappeared. All eleven apparent additions were steps already recorded under the same map key and a different objective. Five moved from `SCL_CursedFist_COMPLETION` to `SCL_CursedFist_FoundNote` and six moved from `GLO_Moonrise_Infiltrate` to `GLO_Moonrise_ReachMOO`. At the map-key and step-ID level, there were zero additions and 16 removals.

Five category records marked `CompletedQuests` also disappeared. The separate metadata field named `TimeStamp` fell from `314904` to `294983` even though the embedded `SaveTime` advanced. These differences make the pair difficult to interpret as the effect of the first remembered conversation. The saves do not establish what caused the broader state change.

## First manual save to KF AS Roland

Two steps appeared under map key `HAV_SaveTieflingPrisoners` and objective `HAV_SaveTieflingPrisoners_IntroHav`: `IntroAlfiraFollowup` and `RolanFollowup`. No unlocked steps disappeared. Both new steps appeared in the visited-step list too.

The dialogue log added `HAV_AlfiraTale_Bard.lsj` and `HAV_ProdigyLament_Rolan.lsj` in the same interval. The quest step IDs and dialogue filenames agree on Alfira and Rolan. This is the clearest match between the remembered conversations and the recorded journal changes.

## KF AS Roland to AutoSave 75

One step appeared under map key `HAV_FindRolan` and objective `HAV_FindRolan_Return`: `RolanToHaven`. No unlocked steps disappeared. The step appeared in the visited list too. The new progress record had `QuestUnlocked=False`, so the step’s presence and the value of that flag can differ within the same saved record.

The dialogue log also gained `SCL_Prodigy.lsj` in this interval. This is consistent with the player’s recollection of encountering Rolan after leaving the inn. The autosave captures the changed state, at an unknown distance from the encounter itself.

## Journal indicator and future testing

The number of `QuestProgressSeenUIList` records was 51, 52, 53, and 53 across the four checkpoints. Each of the first two comparisons added a record whose visible value was `Object=1`. That value did not identify the quest associated with the on-screen `!`. The third comparison added a quest step with no change in this list. None of the comparisons establishes when the `!` appeared or whether a pop-up was shown.

A controlled test can save immediately before and after one conversation, then again after opening the journal. Recording the `!` and any pop-up at each point would help separate the saved quest update from the journal’s display behaviour.
