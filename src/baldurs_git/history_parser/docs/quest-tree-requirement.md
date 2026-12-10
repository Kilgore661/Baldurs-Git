# Reconstructing Aelwyn’s quest tree

The History Parser uses quest progression as evidence to reconstruct the tree of saved checkpoints in Aelwyn’s campaign. A node is one distinct save, and a directed edge points from a predecessor checkpoint to a save made by continuing from it. Multiple files with identical content identify the same checkpoint.

## Required scope

The required input is Aelwyn’s campaign, labelled `Aelwen` in the save data. Other campaigns can be used for exploratory testing, where parser failures are research findings.

The tree covers the quest lines recorded across that campaign, including main-story, companion, and side quests. For example, Shadowheart’s *Daughter of Darkness* is part of Aelwyn’s campaign history. Each checkpoint can record progress in several quest lines, and each quest line can be followed across the branches where it appears. [BG3 Wiki’s companion quest reference](https://bg3.wiki/wiki/Daughter_of_Darkness)

The current Aelwen collection contains 124 saves. All 124 produced active and closed quest summaries. Of those, 114 are already in MySQL with journal records, and the 10 newer saves were checked directly with the community parser.

## Abstract quest state

The tertiary quest state is the abstract state we derive from bg3parser and the LSLib journal reader. First define what it represents and what operations History Parser needs. For the controlled fork, start by asking what each checkpoint records about a quest, what changed between checkpoints, and where the evidence leaves the answer unknown. Those examples can guide the choice of types and operations.

The existing MySQL tables give the prototype access to imported parser outputs for these experiments. The representation of the tertiary state and how to store it are open design choices. Use the prototype to clarify the requirements for the quest tree, then design the data types and operations around those requirements. If the prototype is difficult to adapt, its findings can inform a fresh implementation.

## Branching and missing saves

Suppose the player saves A, continues and saves B, then reloads A and later saves C. The tree has edges A → B and A → C, even though C was written after B. A recorded edge may represent the nearest known predecessor if an intermediate save has disappeared. The original start of a game may also be missing. Keep observed roots distinct from known game starts.

Use the identified set of Aelwyn saves as input. Fields such as `GameID` and `GameSessionID` need to be checked against known histories before using them to infer ancestry.

## Backtracking to a branch point

For the next prototype, collapse each consecutive run with the same recorded quest-step set into a node represented by its first save. Keep every save in the run available by filename. If the same step set reappears after a change, give it a separate node.

When a new checkpoint appears to break from the preceding path, search back along that path. Compare the new state with the current candidate. If the new state can extend the candidate’s state, return that candidate. If it cannot, repeat the comparison with the candidate’s predecessor. Reaching the start without a match leaves the branch point unresolved. If a comparison is unknown, preserve that candidate as a possibility. If the path itself is uncertain, apply the rule to each plausible path and retain the results.

For example, if the preceding path reached `abcd` and the new checkpoint records `abce`, test `abcd` first and then `abc`. The checkpoint at `abc` is the first compatible candidate encountered on the way back. If the available saves skip that point, report the nearest compatible checkpoint on that path and leave the exact fork unresolved. If both sequences of actual checkpoints are known, the branch point is the end of their longest common prefix.

The backtracking rule can be specified recursively even if the implementation walks the path in a loop. Its comparison can also be recursive at a different level. If the quest state exposes a rooted DAG, match the corresponding nodes and check the outgoing branches in turn, keeping a consistent match for any node reached by multiple branches. For now, the available comparison checks whether the new checkpoint contains all of a candidate’s recorded unlocked steps, under the hypothesis that those steps persist during ordinary play.

## Parent evidence and uncertainty

Use embedded save time to order plausible candidates. Test which other already-parsed fields can rule out or support a proposed predecessor. Quest and story state may be useful if a recorded fact separates two routes and its meaning is understood. Inventory and location can help, with transfers, travel, losses, and parser gaps considered. An earlier row with no reported bell and a later row with the bell give an interval. The rows alone do not show that the later save descended from the earlier one.

Each node has at most one parent in the reconstructed tree. When the evidence supports several parents, keep the candidates and their evidence available and leave the chosen parent unresolved. The result can show the supported branches even when some edges are missing or ambiguous.

## First experiment

Record the true parents while making a controlled set of saves. Make A, progress to B, reload A, then make C after a different action. Include a known linear continuation and try to recover both cases using the existing imported data. Compare the inferred edges against the recorded parents. Use any quest or story fields that distinguish the cases and keep deeper quest interpretation for a separate task. Expand to the full Aelwen collection after the test can distinguish chronological order from ancestry and express uncertainty.
