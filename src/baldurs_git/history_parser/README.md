# History Parser

History Parser explores how saves in a playthrough relate. The current probe writes CSVs for comparing quest progress, and the [SQL examples](../../../examples/README.md) compare parsed snapshots already in MySQL. The next requirement is [reconstructing Aelwyn’s quest tree](docs/quest-tree-requirement.md).

## Aelwyn’s quest history prototype

After [setting up the LSLib probe](../../../README.md#running-the-probes), run the prototype from the repository root in PowerShell. It reads Aelwyn’s `.lsv` files directly from the local BG3 save folder and uses Graphviz (`dot` on `PATH`) to render the SVG.

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
python -m baldurs_git.history_parser.quest_history
```

Pass a directory to use a different input folder. The saved leader defaults to Aelwyn (`Aelwen` in the files). Use `--main` to try another leader and supply a folder for one playthrough if several share that name. `--quest` adds a trace for one internal `q_id`. `FOR_UnfortunateGnome` is *Rescue the Gnome*.

Each run writes both an SVG and its DOT source to [reports](../../../reports/README.md) with matching names that include the run’s UTC timestamp. The command prints both paths. Use `--dot PATH.dot` to choose a different output location or base name. If either file already exists, the app adds a numeric suffix to both names.

In the [quest-state DAG](docs/quest-dag-proposal.md), each distinct unlocked step set is one node. Solid edges are supported by consecutive readable checkpoints. Dashed edges are inferred by backtracking along the preceding path after steps disappear. The terminal report gives the candidate branch points and the filenames that exposed them.

## Quest journal CSVs

After [setting up the probes](../../../README.md#running-the-probes), run from the repository root:

```powershell
python -m baldurs_git.history_parser.probe_all_saves 'C:\path\to\Savegames\Story' --output-dir reports
```

See the [app documentation](docs/README.md) for the proposal and research notes, and the [reports guide](../../../reports/README.md) for the CSV contents.
