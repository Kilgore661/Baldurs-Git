# Clue Compiler proposal

Given one BG3 save and a specific player question such as “Why can’t I open this door?”, Clue Compiler prepares what an AI needs to answer it. The repo provides the save readers and reusable prompt instructions. Its output brings together the player’s question, relevant evidence from the save, any game reference material needed to interpret that evidence, and the requested spoiler level. The player can give that material to the AI they already use, which writes the response.

## Evidence from the save

The shared Save State probe already exports the quest journal and party location. The separate Osiris reader can retrieve named databases with facts such as quest acceptance, closure, and story flags. For a locked door, the question may call for the party’s location, a relevant quest or subquest update, and evidence about the door or its key where available. Claims about a missing key should say which inventories were checked. If inventory hasn’t been inspected, whether the party has the key remains unknown.

## Instructions for the answer

- **Nudge** gives the player one concrete thing to revisit or try. For the first player we’re designing for, start with a specific clue they’ve already encountered when the save supports it. For example, “Remember talking to A at X? Have you checked the journal update from that conversation?” If they’ve read it and are still stuck, point to one detail worth rereading while keeping the solution hidden.
- **Next step** names the relevant action, location, or lead.
- **Walkthrough** gives the steps needed to get past the blocker.

A recorded conversation or journal update shows what the player had a chance to learn. Whether they read or understood the clue is something to ask them. The prompt should ground its claims about the playthrough in the supplied evidence and make clear when a relevant fact is unknown.

## First trial

Use one known save and one blocked-progress question. Assemble the question, evidence, and instructions using the existing exports, then give them to an AI at the Nudge level. Check whether the answer gives the player a specific clue to revisit without revealing the solution. Use any missing evidence to decide which field to extract next.
