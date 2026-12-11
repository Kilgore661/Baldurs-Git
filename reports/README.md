# Generated reports

The [History Parser quest history command](../src/baldurs_git/history_parser/README.md#aelwyns-quest-history-prototype) writes an SVG and a matching Graphviz DOT file here on each run. The filenames include a UTC timestamp, so you can keep and compare earlier versions.

The [History Parser bulk probe](../src/baldurs_git/history_parser/README.md) can write these CSVs here with `--output-dir reports`:

- `quest-state-saves.csv` contains one row per save with metadata, quest counts, and diagnostics.
- `quest-state-steps.csv` contains one row per unlocked quest step per save.

Git ignores the generated graphs, CSVs, and SQL import scripts in this directory. Import scripts can contain save data and local paths. Reusable, read-only queries belong in [examples](../examples/README.md).
