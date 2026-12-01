# Save State

`inspect_save()` in [`probe_save.py`](probe_save.py) reads one `.lsv` with LSLib and returns a Python dictionary. The command below prints that report as JSON, including save metadata, structured quest progress, and the decoded journal as LSX text.

After [setting up the probes](../../../README.md#running-the-probes), run:

```powershell
python -m baldurs_git.save_state.probe_save 'C:\path\to\save.lsv'
```

See the [save-format research](docs/README.md) for details on which fields are understood and which questions remain open.
