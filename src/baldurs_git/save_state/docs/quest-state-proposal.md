# BG3 QuestState Investigation Proposal

This is the first save format investigation in the [original history proposal](../../history_parser/docs/baldurs-git-proposal.md). It will establish what Baldur’s Gate 3 saves record about quest progress and how precisely we can interpret those records. The first outputs are an extension to the existing read-only probe and a short findings note. Grouping checkpoints or testing ancestry can follow if the recorded state supports it.

## What we know so far

Larian documents a journal hierarchy of quests, objectives, and named steps. Its scripting API distinguishes unlocking a step from accepting or closing a quest. These are game concepts and operations. Their correspondence to the fields in a save is part of the investigation. [Larian’s journal structure](https://docs.baldursgate3.game/index.php?title=Journal_Structure_Overview) · [Larian’s journal scripting calls](https://docs.baldursgate3.game/index.php?title=Journal:_Osiris_Calls)

In Aelwen’s `Dead End.lsv`, LSLib decoded a `Journal` region in `Globals.lsf`. Its `QuestsProgress` map contained 79 distinct keys and 398 unlocked objective-and-step pairs. Of the map keys, 52 exactly matched a `QuestID` in the journal’s category records. Some bare step IDs appeared under multiple objectives. The existing [save probe](../probe_save.py) reports objective-and-step pairs. The proposed model will also retain their enclosing map keys.

## Provisional QuestState model

`QuestState` represents the journal in one save. It holds the decoded `Journal` tree and provides typed access to the progress records and journal category records. A progress record exposes its `MapKey`, `ObjectiveID`, unlocked and visited step IDs, and other readable fields under their observed names or clearly documented equivalents.

The decoded tree preserves field types, nesting, recorded sequence, repeated entries, unknown subtrees, and the distinction between an absent field and an empty list. Start with a sequence of progress records and allow a key lookup to return multiple matches. Treat exact IDs and their nesting as evidence of association. Naming patterns can help a reader navigate the data. Preserve readable fields such as `QuestDisabled` and `CurrentGameTime` while their interpretation is open.

## Validation cycle

1. Extend the read-only probe to keep the decoded journal and expose the provisional typed view. Record the decoder version and save checksum so checks can be repeated.
2. Start with `Dead End.lsv` and a small sample of Aelwen saves from different points in the campaign. Note surprises such as unexpected fields, different nesting, repeated keys, or missing expected fields. Record any files the probe cannot decode.
3. Use Larian’s documentation for engine concepts and individual saves for observed structure. Use a controlled comparison when it answers a specific question about behaviour, such as what changes when a quest step unlocks or a quest closes. Record unresolved questions, including what the unmatched map keys represent and what an absent entry can tell us.
4. Revise the model when a discrepancy exposes an assumption or a comparison changes our understanding of a field. Rerun the same sample after each revision. Add saves from another campaign or game version when they help answer a specific question.

## Deliverables and completion criteria

- An extension to the existing read-only Python probe that keeps the decoded `Journal` and exposes a provisional `QuestState` view.
- A short findings note naming the sampled saves, recording discrepancies, and distinguishing Larian’s documented behaviour, observations from saves, and open questions.

The investigation is complete when the probe and provisional model have been checked on the sample, unfamiliar structures remain visible in the decoded tree, and the findings note records what we learned. A smaller representation can be derived for a specific question later. For example, a set of `(MapKey, ObjectiveID, StepID)` triples can represent equality of recorded unlocked steps.
