# History Parser

History Parser explores how saves in a playthrough relate, including where a player may have reloaded an earlier checkpoint and taken another path. The current probe scans a save directory and writes two CSVs for comparing quest progress. Reconstructing branches is proposed work.

After [setting up the probes](../../../README.md#running-the-probes), run from the repository root:

```powershell
python -m baldurs_git.history_parser.probe_all_saves 'C:\path\to\Savegames\Story' --output-dir reports
```

See the [app documentation](docs/README.md) for the proposal and research notes, and the [reports guide](../../../reports/README.md) for the CSV contents.
