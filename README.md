# Baldur’s Git

This is a very exploratory Baldur’s Gate 3 project. It started with a simple question about which save came just before the party acquired the Summon Golem Bell. Trying to answer it led to more ideas about what players might want to ask their saves, and showed how easily a query can spoil the game.

The code is exploratory, and we’ve barely begun to explore what questions it might answer. A future query might ask “Where can I find a shield that gives +2 AC and grants Hunter’s Mark?” Answering that would combine several item properties with evidence from the player’s save.

## Prototype approach

The current code is a prototype. Early decisions such as using MySQL are provisional. They let us try real questions against saves and discover what players need and what the data can support.

Before building an app beyond the prototype stage, start with a thorough use-case exercise. Establish what players want to ask, what evidence supports each answer, and how much information each query should reveal. Use those requirements to design the app before implementing it. If adapting the prototype would make that design awkward, keep what we learned and start the implementation afresh.

## Spoilers and direct database access

*Caveat usor.* A broad query for an Arrow of Roaring Thunder could reveal which living character is carrying one, giving away a pickpocketing opportunity the player hadn’t discovered. “Which vendor sells one?” or “Is there one on a corpse I can loot?” gives the search a scope the player actually wants. Quest and story records could likewise reveal plot details. We haven’t explored those spoilers yet.

Non-developers should start with [Save Queries](src/baldurs_git/save_queries/README.md). Its first option is **Find item**, which searches the current party and lets you opt into other scopes. It matches exact item names by default because a [partial search](src/baldurs_git/save_queries/README.md#exact-and-partial-item-names) can reveal items you didn’t know existed. If it can’t answer a question, think carefully about what you’re willing to learn before querying the database directly.

## Project components

The apps share a way to read a saved game and export its state.

- [Save Queries](src/baldurs_git/save_queries/README.md) is the player-facing menu for the latest imported save.
- [History Parser](src/baldurs_git/history_parser/README.md) compares saves. Its next requirement is to reconstruct Aelwyn’s quest tree.
- [Clue Compiler](src/baldurs_git/clue_compiler/README.md) is a proposal for giving an AI enough context from one save to answer a player’s question at their chosen spoiler level.
- [Save State](src/baldurs_git/save_state/README.md) reads saves and imports parsed data into MySQL. Use the [bulk import guide](src/baldurs_git/save_state/docs/mysql-bulk-import.md) to load a collection.
- [SQL examples](examples/README.md) find characters and items, compare companions, and order saves by time. [Reports](reports/README.md) holds generated files. [Old notes](old/README.md) holds other BG3 material.

The [handoff](HANDOFF.md) records what the first collection import recovered and where to start the next conversation.

## Running the probes

The probes need Python 3.11 or newer and [a local copy of LSLib](.tools/README.md). From the repository root, make the package available in your current PowerShell session:

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
```

You can also install the package in editable mode with `python -m pip install -e .`.
