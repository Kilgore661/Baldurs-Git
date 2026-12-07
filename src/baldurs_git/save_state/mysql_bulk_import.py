"""Load a directory of BG3 saves into the local baldurs_git MySQL database."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryFile
from time import monotonic
import xml.etree.ElementTree as ET

from .community_report import parser_environment
from .mysql_import import SCHEMA, checksum, literal, write_import
from .probe_save import DEFAULT_DIVINE, DEFAULT_LSLIB_RELEASE


DEFAULT_SAVE_ROOT = (
    Path.home() / "AppData" / "Local" / "Larian Studios" / "Baldur's Gate 3"
    / "PlayerProfiles" / "Public" / "Savegames" / "Story"
)


class MySQL:
    def __init__(self, command):
        self.command = command

    def execute(self, *, sql=None, stream=None):
        result = subprocess.run(
            self.command, input=sql, stdin=stream, capture_output=True,
            encoding="utf-8", errors="replace",
        )
        if result.returncode:
            raise ValueError(result.stderr.strip() or f"mysql exited with {result.returncode}")
        return result.stdout


def mysql_client(executable, login_path, port):
    return MySQL([
        str(executable), "--no-defaults", f"--login-path={login_path}", "--protocol=TCP",
        "--host=127.0.0.1", f"--port={port}", "--connect-timeout=5",
        "--skip-reconnect", "--batch", "--raw", "--skip-column-names",
        "--default-character-set=utf8mb4",
    ])


def default_mysql():
    if executable := shutil.which("mysql"):
        return Path(executable)
    return (
        Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        / "MySQL" / "MySQL Server 8.0" / "bin" / "mysql.exe"
    )


def record_existing_path(mysql, source, digest):
    path = str(source)
    mysql.execute(sql=(
        "INSERT INTO baldurs_git.save_files (save_id, path_sha256, source_path) "
        f"SELECT save_id, UNHEX(SHA2({literal(path)}, 256)), {literal(path)} "
        f"FROM baldurs_git.saves WHERE sha256 = {literal(digest)} "
        "ON DUPLICATE KEY UPDATE source_path = save_files.source_path;"
    ))


def import_saves(mysql, sources, divine, release, parser_dir, dependencies, *, rebuild=False):
    if not sources:
        raise ValueError("no .lsv files found; database was not opened")
    started = monotonic()
    total = len(sources)
    print(f"Found {total} save files. Mode: {'rebuild' if rebuild else 'update'}.", flush=True)
    mysql.execute(sql="SELECT 1;")
    schema = SCHEMA.read_text(encoding="utf-8")
    if rebuild:
        schema = "DROP DATABASE IF EXISTS baldurs_git;\n" + schema
    mysql.execute(sql=schema)
    rows = mysql.execute(sql="SELECT HEX(sha256) FROM baldurs_git.saves;")
    known = {bytes.fromhex(row) for row in rows.splitlines()}

    loaded = skipped = failed = 0
    for processed, source in enumerate(sources, start=1):
        try:
            digest = checksum(source)
            if digest in known:
                record_existing_path(mysql, source, digest)
                skipped += 1
                status = "Already present"
            else:
                with TemporaryFile(mode="w+", encoding="utf-8", newline="\n") as sql:
                    write_import(
                        sql, source, divine, release, parser_dir=parser_dir,
                        dependencies=dependencies, include_schema=False, expected_digest=digest,
                    )
                    sql.flush()
                    sql.seek(0)
                    mysql.execute(stream=sql)
                known.add(digest)
                loaded += 1
                status = "Loaded"
        except (OSError, ValueError, ET.ParseError, subprocess.TimeoutExpired) as error:
            failed += 1
            status = "Failed: " + " ".join(str(error).splitlines())
        elapsed = int(monotonic() - started)
        print(
            f"{loaded} out of {total} saves loaded in {elapsed}s "
            f"({processed} processed, {skipped} skipped, {failed} failed) - {source.name}: {status}",
            flush=True,
        )
    return int(failed > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=DEFAULT_SAVE_ROOT)
    parser.add_argument(
        "--rebuild", action="store_true",
        help="DROP and recreate baldurs_git before loading; default is to update it",
    )
    parser.add_argument("--community-parser-dir", type=Path, required=True)
    parser.add_argument("--community-deps-dir", type=Path)
    parser.add_argument("--divine", type=Path, default=DEFAULT_DIVINE)
    parser.add_argument("--lslib-release", default=DEFAULT_LSLIB_RELEASE)
    parser.add_argument("--mysql", type=Path, default=default_mysql())
    parser.add_argument("--login-path", default="baldurs_git")
    parser.add_argument("--port", type=int, default=3306)
    args = parser.parse_args()
    try:
        root = args.directory.resolve(strict=True)
        if not root.is_dir():
            raise ValueError(f"not a save directory: {root}")
        sources = sorted(path for path in root.rglob("*") if path.suffix.lower() == ".lsv" and path.is_file())
        if not sources:
            raise ValueError(f"no .lsv files found under {root}")
        if not 1 <= args.port <= 65535:
            raise ValueError("--port must be between 1 and 65535")
        for executable in (args.mysql, args.divine):
            if not executable.is_file():
                raise ValueError(f"executable not found: {executable}")
        parser_dir = args.community_parser_dir.resolve(strict=True)
        dependencies = args.community_deps_dir.resolve(strict=True) if args.community_deps_dir else None
        if dependencies is not None and not dependencies.is_dir():
            raise ValueError(f"not a dependency directory: {dependencies}")
        env, _ = parser_environment(parser_dir, dependencies)
        preflight = subprocess.run(
            [sys.executable, "-B", "-m", "bg3parser", "--help"], cwd=parser_dir, env=env,
            capture_output=True, encoding="utf-8", errors="replace", timeout=15,
        )
        if preflight.returncode:
            raise ValueError(f"community parser did not start: {preflight.stderr.strip()}")
        return import_saves(
            mysql_client(args.mysql.resolve(), args.login_path, args.port), sources,
            args.divine.resolve(), args.lslib_release, parser_dir, dependencies, rebuild=args.rebuild,
        )
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
