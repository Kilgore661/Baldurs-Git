# Bulk import saves into MySQL

The bulk importer uses the same LSLib and [community parser](mysql-import.md#include-the-community-parsers-report) as the single-save importer. It connects directly to the local MySQL server.

## Set up the MySQL login once

In PowerShell, use the MySQL account you use in Workbench. This example uses `root`. Enter its password at the prompt. The importer uses the named MySQL login path and takes no password argument.

```powershell
& "$env:ProgramFiles\MySQL\MySQL Server 8.0\bin\mysql_config_editor.exe" set --login-path=baldurs_git --host=127.0.0.1 --port=3306 --user=root --password
```

## Import the collection

Run these lines from the repository root in the same PowerShell window. The first line lets Python find the code under `src`. **`--rebuild` drops the entire `baldurs_git` database at the start.** Run one importer at a time.

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
python -m baldurs_git.save_state.mysql_bulk_import --rebuild `
  --community-parser-dir .tools/inventory-check-7f213c `
  --community-deps-dir .tools/inventory-check-7f213c-deps
```

Remove `--rebuild` for an update or to resume an interrupted import. The default input is the game's local `Savegames\Story` folder. Pass a directory as the first positional argument to scan somewhere else. Remove `--community-deps-dir` if the dependencies are already installed in the Python environment.

Each save commits separately. The importer prints a line after each file, such as `12 out of 123 saves loaded in 23s (12 processed, 0 skipped, 0 failed)`. Files with a known SHA-256 are skipped, with new paths recorded for extra copies. The update mode does not upgrade an earlier import of the same content. Paths for saves no longer on disk remain in the database.

An import failure is reported with the filename, and the importer continues with the other files. It exits with status 1 if any file failed. A committed save may still have individual decoder limitations, which can be checked in `import_coverage`.
