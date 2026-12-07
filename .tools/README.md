# Local tools

## LSLib

Download [LSLib 1.20.4](https://github.com/Norbyte/lslib/releases/tag/v1.20.4) and unpack it so `Divine.exe` and `LSLib.dll` are at `.tools/lslib/1.20.4/Packed/Tools/`. The release requires .NET 8. PowerShell 7.4 or newer is needed for the separate Osiris reader.

## Community parser

Use the [bg3-savefile-parser source](https://github.com/DanFinchUK/bg3-savefile-parser) with its bundled `data/gamedata.json`. The local copy used for testing is in `.tools/inventory-check-7f213c`. That directory name is a local label. The copy had no usable Git metadata to verify its exact upstream revision. Save imports store a fingerprint of the Python sources and lookup data they used.

To reproduce the directory layout used by the [bulk import command](../src/baldurs_git/save_state/docs/mysql-bulk-import.md), put an upstream checkout that offers `--all --all-spells --json` in `.tools/inventory-check-7f213c`. For a fresh workspace, clone it and install the dependency versions used locally from the repository root:

```powershell
git clone https://github.com/DanFinchUK/bg3-savefile-parser.git .tools/inventory-check-7f213c
python -m pip install --target .tools/inventory-check-7f213c-deps lz4==4.4.5 zstandard==0.25.0 Jinja2==3.1.6 MarkupSafe==3.0.4
```

The importer also uses the MySQL 8.0 client. The local version used for testing was 8.0.44. Git ignores the two local parser directories and the LSLib installation.
