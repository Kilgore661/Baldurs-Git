"""Run the existing community parser and split its JSON into ordered collections."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def parser_environment(parser_dir, dependencies=None):
    package = parser_dir / "bg3parser"
    if not (package / "__main__.py").is_file():
        raise ValueError(f"no bg3parser CLI in {parser_dir}")

    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    bundled_names = parser_dir / "data" / "gamedata.json"
    name_data = env.get("BG3_GAMEDATA_JSON")
    if name_data or bundled_names.is_file():
        name_data = Path(name_data).resolve(strict=True) if name_data else bundled_names
        env["BG3_GAMEDATA_JSON"] = str(name_data)

    search_paths = [str(parser_dir)]
    if dependencies is not None:
        search_paths.append(str(dependencies))
    if env.get("PYTHONPATH"):
        search_paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(search_paths)
    return env, name_data


def read_report(save, parser_dir, dependencies=None, inspect=None):
    env, name_data = parser_environment(parser_dir, dependencies)
    sources = sorted((
        *(parser_dir / "bg3parser").rglob("*.py"), *(parser_dir / "data").rglob("*.json")
    ))
    fingerprint = hashlib.sha256()
    for path in sources:
        fingerprint.update(path.relative_to(parser_dir).as_posix().encode("utf-8") + b"\0")
        with path.open("rb") as stream:
            fingerprint.update(hashlib.file_digest(stream, "sha256").digest())
    if name_data:
        with name_data.open("rb") as stream:
            fingerprint.update(b"BG3_GAMEDATA_JSON\0" + hashlib.file_digest(stream, "sha256").digest())

    options = ["--all", "--all-spells", "--json"]
    if inspect is not None:
        options.extend(("--inspect", inspect))
    process = subprocess.run(
        [sys.executable, "-B", "-m", "bg3parser", str(save), *options],
        cwd=parser_dir, env=env, capture_output=True, encoding="utf-8", timeout=180,
    )
    if process.returncode:
        raise ValueError("community parser failed: " + process.stderr.strip())
    report = json.loads(process.stdout)
    if not isinstance(report, dict):
        raise ValueError("community parser did not return a JSON report object")
    return report, options, fingerprint.digest()


def split_report(report):
    """Keep objects and scalars in place and split every array by its exact path."""
    collections = []

    def visit(value, path):
        if isinstance(value, dict):
            return {key: visit(child, (*path, key)) for key, child in value.items()}
        if isinstance(value, list):
            entries = []
            collections.append((path, entries))
            entries.extend(visit(child, (*path, index)) for index, child in enumerate(value))
            return []
        return value

    return visit(report, ()), collections


def reconstruct_report(header, collections):
    """Reassemble a report from the header and parent-first collections."""
    for path, entries in collections:
        destination = header
        for component in path[:-1]:
            destination = destination[component]
        if destination[path[-1]] != []:
            raise ValueError(f"expected an array placeholder at {path!r}")
        destination[path[-1]] = entries
    return header
