# Save State

`inspect_save()` in [`probe_save.py`](probe_save.py) reads one `.lsv` with LSLib and returns a Python dictionary. The command below prints that report as JSON, including save metadata, structured quest progress, and the decoded journal as LSX text.

After [setting up the probes](../../../README.md#running-the-probes), run:

```powershell
python -m baldurs_git.save_state.probe_save 'C:\path\to\save.lsv'
```

See the [save-format research](docs/README.md) for details on which fields are understood and which questions remain open.

## Store parsed data in MySQL

- [Import the save collection](docs/mysql-bulk-import.md) with progress reporting, checksum-based updates, and an explicit rebuild mode.
- [Import a single save](docs/mysql-import.md) through a generated SQL script.
- [Database model](docs/mysql-data-model.md) maps the readers' output to tables and named SQL views. [Example queries](../../../examples/README.md) show how to use those tables.

## Read Osiris story state

On Windows, use PowerShell 7.4 or newer and the same local LSLib installation. The [story reader](read_story.ps1) prints a JSON catalogue of named Osiris relations with facts. Osiris calls each relation a database. Pass `-Database` to see the typed columns for one exact relation name, including relations with zero rows.

```powershell
pwsh -NoProfile -File src/baldurs_git/save_state/read_story.ps1 'C:\path\to\save.lsv'
pwsh -NoProfile -File src/baldurs_git/save_state/read_story.ps1 'C:\path\to\StorySave.bin' -Database DB_QuestIsClosed
```

Both forms read the input without modifying it. Use `-LslibPath` to point at another installation's `LSLib.dll`. Database names and values are internal game identifiers. The reader reports them as stored so callers can interpret them alongside the journal.
