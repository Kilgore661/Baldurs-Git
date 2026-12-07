# Reconstructing the save forest

The next History Parser requirement is to reconstruct one tree per fresh game from the collection of saved checkpoints. The collection of trees forms a forest. A node is one distinct save, and a directed edge points from a predecessor checkpoint to a save made by continuing from it. Multiple files with identical content identify the same checkpoint.

## Branching and missing saves

Suppose the player saves A, continues and saves B, then reloads A and later saves C. The tree has edges A → B and A → C, even though C was written after B. A recorded edge may represent the nearest known predecessor if an intermediate save has disappeared. The original start of a game may also be missing. Keep observed roots distinct from known game starts.

Group saves by playthrough before connecting them. A display name is evidence for grouping, and the same name can belong to multiple games. The existing data includes two characters called Tav with different races and session IDs. Fields such as `GameID` and `GameSessionID` need to be checked against known histories before using them as campaign identifiers.

## Parent evidence and uncertainty

Use embedded save time to order plausible candidates. Test which other already-parsed fields can rule out or support a proposed predecessor. Quest and story state may be useful if a recorded fact separates two routes and its meaning is understood. Inventory and location can help, with transfers, travel, losses, and parser gaps considered. An earlier row with no reported bell and a later row with the bell give an interval. The rows alone do not show that the later save descended from the earlier one.

Each node has at most one parent in the reconstructed tree. When the evidence supports several parents, keep the candidates and their evidence available and leave the chosen parent unresolved. A collection with missing or ambiguous edges can still show reliable parts of the forest.

## First experiment

Record the true parents while making a controlled set of saves. Make A, progress to B, reload A, then make C after a different action. Include a known linear continuation and try to recover both cases using the existing imported data. Compare the inferred edges against the recorded parents. Use any quest or story fields that distinguish the cases and keep deeper quest interpretation for a separate task. Expand to the existing save collection after the test can distinguish chronological order from ancestry and express uncertainty.
