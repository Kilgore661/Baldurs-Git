"""Prepare a transactional MySQL import script for one BG3 save."""

import argparse
import base64
import gzip
import hashlib
from itertools import islice
import json
from pathlib import Path
import shutil
import subprocess
from subprocess import TimeoutExpired
from tempfile import NamedTemporaryFile, TemporaryDirectory
import xml.etree.ElementTree as ET

from .community_report import read_report, split_report
from .probe_save import (
    DEFAULT_DIVINE,
    DEFAULT_LSLIB_RELEASE,
    extract_member,
    metadata_fields,
    package_entries,
    read_quest_state,
    run_divine,
)


SCHEMA = Path(__file__).with_name("mysql_schema.sql")
INVENTORY_PROJECTION = Path(__file__).with_name("mysql_inventory.sql")
IMPORTER_VERSION = 4
CHUNK_BYTES = 64 * 1024
STORY_READER = Path(__file__).with_name("read_story.ps1")


def literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, (bool, int)):
        return str(int(value))
    if isinstance(value, bytes):
        return f"X'{value.hex()}'"
    return "CONVERT(" + literal(value.encode("utf-8")) + " USING utf8mb4)"


def insert(sql, table, keys, rows):
    rows = iter(rows)
    while batch := list(islice(rows, 64)):
        values = [
            "(" + ", ".join((*keys, *(literal(value) for value in row))) + ")"
            for row in batch
        ]
        sql.write(f"INSERT INTO {table} VALUES " + ",\n".join(values) + ";\n")


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def export_quest_state(sql, keys, state):
    for ordinal, progress in enumerate(state.progress):
        insert(sql, "quest_progress", keys, [(
            ordinal, progress.map_key, progress.objective_id,
            progress.quest_unlocked, progress.quest_disabled, progress.unlocked_by_step_id,
        )])
        for kind, steps in (
            ("unlocked", progress.unlocked_step_ids), ("visited", progress.visited_step_ids),
        ):
            insert(sql, "quest_steps", keys, (
                (ordinal, kind, position, step_id) for position, step_id in enumerate(steps)
            ))
    insert(sql, "quest_categories", keys, (
        (ordinal, category.quest_id, category.category_id)
        for ordinal, category in enumerate(state.categories)
    ))


def export_party(sql, keys, info):
    if not isinstance(info, dict) or not isinstance(info.get("Active Party"), dict):
        return
    characters = info["Active Party"].get("Characters")
    if not isinstance(characters, list):
        return

    def text(record, key):
        value = record.get(key)
        return value if isinstance(value, str) else None

    def number(record, key):
        value = record.get(key)
        return value if type(value) is int else None

    for ordinal, character in enumerate(characters):
        if not isinstance(character, dict):
            continue
        position = character.get("Position")
        insert(sql, "party_members", keys, [(
            ordinal, text(character, "Origin"), text(character, "Race"),
            number(character, "Level"), number(character, "Experience Points (Current level)"),
            number(character, "Experience Points (Total)"), text(character, "Subregion"),
            json.dumps(position) if isinstance(position, list) else None,
        )])
        classes = character.get("Classes")
        if isinstance(classes, list):
            insert(sql, "party_member_classes", keys, (
                (ordinal, index, text(entry, "Main"), text(entry, "Sub"))
                for index, entry in enumerate(classes) if isinstance(entry, dict)
            ))


def export_story(sql, keys, divine, extracted):
    story = extracted.rename(extracted.with_suffix(".bin"))
    jsonl = extracted.with_suffix(".jsonl")
    try:
        with jsonl.open("wb") as output:
            result = subprocess.run(
                ["pwsh", "-NoProfile", "-NonInteractive", "-File", str(STORY_READER),
                 str(story), "-AllFacts", "-LslibPath", str(divine.with_name("LSLib.dll"))],
                stdout=output, stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
                timeout=180,
            )
        if result.returncode:
            raise ValueError(result.stderr.strip() or f"story reader exited with {result.returncode}")
    except (OSError, ValueError, TimeoutExpired) as error:
        insert(sql, "story_decodes", keys, [(None, None, str(error))])
        return

    with jsonl.open(encoding="utf-8-sig") as rows:
        header = json.loads(rows.readline())
        insert(sql, "story_decodes", keys, [(header["osiris_version"], header["database_count"], None)])
        database_count = 0
        for line in rows:
            database = json.loads(line)
            index, facts = database["index"], database["facts"]
            if len(facts) != database["fact_count"]:
                raise ValueError(f"Story reader reported inconsistent fact count for database {index}")
            insert(sql, "story_databases", keys, [(index, database["name"], len(facts))])
            insert(sql, "story_facts", keys, (
                (index, ordinal, json.dumps(fact["columns"], separators=(",", ":"), allow_nan=False))
                for ordinal, fact in enumerate(facts)
            ))
            database_count += 1
        if database_count != header["database_count"]:
            raise ValueError("Story reader reported an inconsistent database count")


def export_community_report(sql, save, parser_dir, dependencies, inspect):
    report, options, fingerprint = read_report(save, parser_dir, dependencies, inspect)
    header, collections = split_report(report)
    run_key = ("@run_id",)

    def encode(value):
        return json.dumps(value, separators=(",", ":"), allow_nan=False)

    insert(sql, "community_reports", run_key, [(fingerprint, encode(options), encode(header))])
    for collection_id, (path, entries) in enumerate(collections):
        owner = path[1] if len(path) >= 3 and isinstance(path[1], int) else None
        name = path[-1] if isinstance(path[-1], str) else None
        insert(sql, "community_collections", run_key, [(
            collection_id, encode(path), path[0], name, owner, len(entries),
        )])
        insert(sql, "community_entries", (*run_key, str(collection_id)), (
            (ordinal, encode(entry)) for ordinal, entry in enumerate(entries)
        ))


def export_member(sql, divine, save, scratch, ordinal, name):
    keys = ("@run_id", str(ordinal))
    extracted = scratch / "member"
    lsx = scratch / "member.lsx"
    archive_name = name.casefold()
    metadata = journal = info = diagnostic = None
    try:
        extract_member(divine, save, name, extracted)
        status, payload_format, payload = "preserved", "binary", extracted
        if archive_name.endswith(".lsf"):
            # Divine infers the input resource format from the file extension.
            resource = extracted.rename(scratch / "member.lsf")
            run_divine(divine, "convert-resource", resource, "-d", str(lsx))
            if archive_name in {"meta.lsf", "globals.lsf"}:
                xml = ET.parse(lsx).getroot()
                if archive_name == "meta.lsf":
                    metadata = metadata_fields(xml)
                else:
                    journal = read_quest_state(xml)
                    diagnostic = "\n".join(journal.observations) or None
            status, payload_format, payload = "decoded", "lsx", lsx
        elif archive_name.endswith(".json"):
            info = extracted.read_text(encoding="utf-8-sig")
            json.loads(info)
            status, payload_format = "decoded", "json"
    except (OSError, ValueError, ET.ParseError, TimeoutExpired) as error:
        diagnostic = str(error)
        status = "failed"
        payload = next(
            (path for path in (extracted, scratch / "member.lsf") if path.is_file()), None
        )
        payload_format = "binary" if payload else None
        metadata = journal = info = None

    insert(sql, "member_results", ("@run_id", "@save_id"), [(
        ordinal, status, payload_format, checksum(payload) if payload else None,
        payload.stat().st_size if payload else None, diagnostic,
    )])
    if payload is not None:
        compressed = scratch / "payload.gz"
        with payload.open("rb") as source, gzip.open(compressed, "wb") as target:
            shutil.copyfileobj(source, target)
        with compressed.open("rb") as stream:
            for position, chunk in enumerate(iter(lambda: stream.read(CHUNK_BYTES), b"")):
                encoded = base64.b64encode(chunk).decode("ascii")
                sql.write(
                    "INSERT INTO member_payload_chunks VALUES "
                    f"(@run_id, {ordinal}, {position}, FROM_BASE64('{encoded}'));\n"
                )
    if metadata is not None:
        insert(sql, "save_metadata", keys, (
            (position, field.get("node"), field.get("id"), field.get("type"), field.get("value"))
            for position, field in enumerate(metadata)
        ))
    if info is not None and archive_name == "saveinfo.json":
        insert(sql, "save_info", keys, [(info,)])
        export_party(sql, keys, json.loads(info))
    if journal is not None:
        export_quest_state(sql, keys, journal)
    if status == "preserved" and archive_name == "storysave.bin":
        export_story(sql, keys, divine, extracted)


def write_import(
    sql, source, divine, release, parser_dir=None, dependencies=None, inspect=None,
    *, include_schema=True, expected_digest=None,
):
    with TemporaryDirectory(prefix="bg3-mysql-") as directory:
        scratch = Path(directory)
        save = scratch / source.name
        shutil.copyfile(source, save)
        digest = checksum(save)
        if expected_digest is not None and digest != expected_digest:
            raise ValueError("save changed after its checksum was read; retry on the next update")
        entries = package_entries(divine, save)
        source_path = str(source)

        sql.write(SCHEMA.read_text(encoding="utf-8") if include_schema else "USE baldurs_git;\n")
        sql.write("\nSTART TRANSACTION;\n")
        sql.write(
            "INSERT INTO saves (sha256, byte_length) "
            f"VALUES ({literal(digest)}, {save.stat().st_size}) "
            "ON DUPLICATE KEY UPDATE save_id = LAST_INSERT_ID(save_id);\n"
            "SET @save_id = LAST_INSERT_ID();\n"
        )
        path_digest = hashlib.sha256(source_path.encode("utf-8")).digest()
        sql.write(
            "INSERT INTO save_files VALUES "
            f"(@save_id, {literal(path_digest)}, {literal(source_path)}) "
            "ON DUPLICATE KEY UPDATE source_path = save_files.source_path;\n"
        )
        sql.write(
            "INSERT INTO import_runs (save_id, importer_version, decoder_release) "
            f"VALUES (@save_id, {IMPORTER_VERSION}, {literal(release)});\n"
            "SET @run_id = LAST_INSERT_ID();\n"
        )

        for ordinal, entry in enumerate(entries):
            name, size = entry["name"], entry["bytes"]
            sql.write(
                "INSERT INTO archive_members VALUES "
                f"(@save_id, {ordinal}, {literal(name)}, {size}) "
                "ON DUPLICATE KEY UPDATE ordinal = archive_members.ordinal;\n"
            )
            with TemporaryDirectory(dir=scratch) as member_scratch:
                export_member(sql, divine, save, Path(member_scratch), ordinal, name)
        if parser_dir is not None:
            export_community_report(sql, save, parser_dir, dependencies, inspect)
            sql.write(INVENTORY_PROJECTION.read_text(encoding="utf-8") + "\n")
        sql.write("COMMIT;\n")
        sql.write("SELECT * FROM import_coverage WHERE run_id = @run_id ORDER BY member_ordinal;\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("save", type=Path)
    parser.add_argument("--output", type=Path, required=True, help="path of the generated SQL script")
    parser.add_argument("--divine", type=Path, default=DEFAULT_DIVINE)
    parser.add_argument("--lslib-release", default=DEFAULT_LSLIB_RELEASE)
    parser.add_argument("--community-parser-dir", type=Path, help="checkout containing bg3parser/")
    parser.add_argument("--community-deps-dir", type=Path, help="optional directory of parser dependencies")
    parser.add_argument("--community-inspect", help="optional item name pattern for bg3parser diagnostics")
    args = parser.parse_args()
    if (args.community_deps_dir or args.community_inspect is not None) and not args.community_parser_dir:
        parser.error("community dependencies and inspection require --community-parser-dir")
    try:
        source = args.save.resolve(strict=True)
        if source.suffix.lower() != ".lsv":
            raise ValueError("the input must be a .lsv save")
        if args.output.suffix.lower() != ".sql":
            raise ValueError("the output path must end in .sql")
        divine = args.divine.resolve(strict=True)
        output = args.output.resolve()
        if output.exists():
            raise ValueError("choose an output file that does not already exist")
        # Publish a complete script only after the archive has been processed.
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=output.parent, delete=False
        ) as stream:
            staged = Path(stream.name)
            try:
                write_import(
                    stream, source, divine, args.lslib_release,
                    parser_dir=args.community_parser_dir.resolve(strict=True) if args.community_parser_dir else None,
                    dependencies=args.community_deps_dir.resolve(strict=True) if args.community_deps_dir else None,
                    inspect=args.community_inspect,
                )
                stream.close()
                with staged.open("rb") as generated, output.open("xb") as destination:
                    try:
                        shutil.copyfileobj(generated, destination)
                    except OSError:
                        destination.close()
                        output.unlink()
                        raise
            finally:
                stream.close()
                staged.unlink()
        print(f"SQL import script: {output}")
    except (OSError, ValueError, TimeoutExpired) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
