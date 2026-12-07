# History Parser

History Parser explores how saves in a playthrough relate. The current probe writes CSVs for comparing quest progress, and the [SQL examples](../../../examples/README.md) compare parsed snapshots already in MySQL. The next requirement is [reconstructing a forest of save trees](docs/save-forest-requirement.md), one tree per fresh game.

After [setting up the probes](../../../README.md#running-the-probes), run from the repository root:

```powershell
python -m baldurs_git.history_parser.probe_all_saves 'C:\path\to\Savegames\Story' --output-dir reports
```

See the [app documentation](docs/README.md) for the proposal and research notes, and the [reports guide](../../../reports/README.md) for the CSV contents.
