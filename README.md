# Baldur’s Git

This repo is a bucket for Baldur’s Gate 3 ideas, notes, and experiments. Its two app ideas share a way to read a saved game and export its state.

- [History Parser](src/baldurs_git/history_parser/README.md) compares saves. Its next requirement is to reconstruct one tree per game from the collection of checkpoints.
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
