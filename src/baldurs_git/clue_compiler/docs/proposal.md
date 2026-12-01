# Clue Compiler proposal

Given one BG3 save and a question such as “Why can’t I unlock this door?”, an AI could combine what the save records about the player’s progress with what it knows about BG3. The player chooses how much of the solution to reveal.

- **Nudge** offers one concrete thing to try while preserving the discovery.
- **Next step** names the relevant action, location, or lead.
- **Walkthrough** gives the steps needed to get past the blocker.

The shared Save State export currently includes quest journal data. For a question about a locked door, a useful export might also include location and inventory if those fields can be decoded. The export should distinguish evidence that an item is absent from a save from a case where inventory has not been inspected.

Start with one known save and one blocked-progress question. Check whether the current quest data supports a useful nudge and use that example to identify the next field to extract.
