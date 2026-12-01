# Baldur’s Git

This repo is a bucket for Baldur’s Gate 3 ideas, notes, and experiments. Its two app ideas share a way to read a saved game and export its state.

- [History Parser](src/baldurs_git/history_parser/README.md) compares saves to work out how a playthrough progressed and where it may have branched.
- [Clue Compiler](src/baldurs_git/clue_compiler/README.md) is a proposal for giving an AI enough context from one save to answer a player’s question at their chosen spoiler level.
- [Save State](src/baldurs_git/save_state/README.md) is the shared code for reading one save and exporting structured data.
- [Reports](reports/README.md) describes the generated CSVs. [Old notes](old/README.md) holds material outside the apps.

## Running the probes

The probes need Python 3.11 or newer and [a local copy of LSLib](.tools/README.md). From the repository root, make the package available in your current PowerShell session:

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
```

You can also install the package in editable mode with `python -m pip install -e .`.
