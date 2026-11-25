"""Inspect one BG3 checkpoint with LSLib and print a JSON report."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET


def run_divine(executable, action, source, *arguments):
    result = subprocess.run(
        [str(executable), "-g", "bg3", "-a", action, "-s", str(source), *arguments],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    if result.returncode:
        details = "\n".join(part.strip() for part in (result.stdout, result.stderr) if part.strip())
        raise ValueError(f"Divine {action} failed ({result.returncode}): {details}")
    return result.stdout


def package_entries(divine, save):
    entries = []
    for line in run_divine(divine, "list-package", save).splitlines():
        name, size, _crc = line.rsplit("\t", 2)
        entries.append({"name": name, "bytes": int(size)})
    if not entries:
        raise ValueError("Divine returned an empty archive listing")
    return entries


def extract_member(divine, save, member, destination):
    run_divine(divine, "extract-single-file", save, "-f", member, "-d", str(destination))
    if not destination.is_file():
        raise ValueError(f"Divine did not extract {member}")


def convert_resource(divine, source):
    output = source.with_suffix(".lsx")
    run_divine(divine, "convert-resource", source, "-d", str(output))
    return ET.parse(output).getroot()


def metadata_fields(metadata):
    fields = []
    for region in metadata.findall("./region"):
        for node in region.iter("node"):
            fields.extend({"node": node.get("id"), **field.attrib} for field in node.findall("attribute"))
    return fields


def unlocked_quest_steps(world):
    """Return unique (objective ID, step ID) pairs in a stable order."""
    markers = set()
    for quest in world.iterfind(".//node[@id='Quest']"):
        objective = quest.find("attribute[@id='ObjectiveID']")
        objective_id = objective.get("value") if objective is not None else None
        for step in quest.findall("./children/node[@id='QuestUnlockedSteps']"):
            step_field = step.find("attribute[@id='QuestUnlockedSteps']")
            step_id = step_field.get("value") if step_field is not None else None
            if not objective_id or not step_id:
                raise ValueError("an unlocked quest step is missing its objective or step ID")
            markers.add((objective_id, step_id))
    return sorted(markers)


def world_state_inventory(world):
    return {
        "unlocked_quest_steps": unlocked_quest_steps(world),
        "node_counts": dict(sorted(Counter(node.get("id", "") for node in world.iter("node")).items())),
        "attribute_counts": dict(
            sorted(Counter(field.get("id", "") for field in world.iter("attribute")).items())
        ),
    }


def inspect_save(divine, source, include_globals):
    with tempfile.TemporaryDirectory(prefix="bg3-history-") as workdir:
        scratch = Path(workdir)
        save = scratch / source.name
        shutil.copyfile(source, save)
        with save.open("rb") as handle:
            checksum = hashlib.file_digest(handle, "sha256").hexdigest()

        entries = package_entries(divine, save)
        members = {entry["name"].casefold(): entry["name"] for entry in entries}
        report = {"save": source.name, "sha256": checksum, "archive": entries}
        for member in ("SaveInfo.json", "meta.lsf", "Globals.lsf"):
            if member == "Globals.lsf" and not include_globals:
                continue
            archive_name = members.get(member.casefold())
            if archive_name is None:
                report[member] = None
                continue
            extracted = scratch / member
            extract_member(divine, save, archive_name, extracted)
            if member == "SaveInfo.json":
                report[member] = json.loads(extracted.read_text(encoding="utf-8-sig"))
            else:
                resource = convert_resource(divine, extracted)
                if member == "meta.lsf":
                    report[member] = metadata_fields(resource)
                else:
                    report[member] = world_state_inventory(resource)
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("save", type=Path, help="path to one .lsv file")
    parser.add_argument("--divine", required=True, type=Path, help="path to LSLib's Divine.exe")
    parser.add_argument(
        "--globals", action="store_true", help="extract unlocked quest steps and inventory Globals.lsf"
    )
    args = parser.parse_args()

    try:
        if args.save.suffix.lower() != ".lsv":
            raise ValueError("the input must be a .lsv save")
        report = inspect_save(args.divine.resolve(strict=True), args.save.resolve(strict=True), args.globals)
    except (OSError, ValueError, ET.ParseError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
