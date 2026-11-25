"""Inspect one BG3 checkpoint with LSLib and print a JSON report."""

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET


DEFAULT_LSLIB_RELEASE = "1.20.4"
DEFAULT_DIVINE = (
    Path(__file__).resolve().parents[3]
    / ".tools" / "lslib" / DEFAULT_LSLIB_RELEASE / "Packed" / "Tools" / "Divine.exe"
)


@dataclass(frozen=True)
class QuestProgress:
    map_key: str | None
    objective_id: str | None
    unlocked_step_ids: tuple[str | None, ...]
    visited_step_ids: tuple[str | None, ...]
    quest_unlocked: bool | None
    quest_disabled: bool | None
    unlocked_by_step_id: str | None


@dataclass(frozen=True)
class QuestCategory:
    quest_id: str | None
    category_id: str | None


@dataclass(frozen=True)
class QuestState:
    journal_lsx: tuple[str, ...]
    progress: tuple[QuestProgress, ...]
    categories: tuple[QuestCategory, ...]
    observations: tuple[str, ...]

    def records_for(self, map_key: str) -> tuple[QuestProgress, ...]:
        return tuple(record for record in self.progress if record.map_key == map_key)


def field_value(node: ET.Element, field_id: str) -> str | None:
    field = node.find(f"attribute[@id='{field_id}']")
    return field.get("value") if field is not None else None


def bool_field(node: ET.Element, field_id: str) -> bool | None:
    value = field_value(node, field_id)
    return {"true": True, "false": False}.get(value.lower()) if value is not None else None


def read_quest_state(world: ET.Element) -> QuestState:
    journals = world.findall("./region[@id='Journal']")
    progress = []
    categories = []
    observations = []
    if len(journals) != 1:
        observations.append(f"Expected one Journal region, found {len(journals)}.")

    for journal in journals:
        for entry in journal.iterfind(".//node[@id='QuestsProgress']"):
            map_key = field_value(entry, "MapKey")
            quests = entry.findall("./children/node[@id='MapValue']/children/node[@id='Quest']")
            if map_key is None or len(quests) != 1:
                observations.append(f"Progress key {map_key!r} has {len(quests)} Quest records.")
            for quest in quests:
                objective_id = field_value(quest, "ObjectiveID")
                unlocked = tuple(
                    field_value(step, "QuestUnlockedSteps")
                    for step in quest.findall("./children/node[@id='QuestUnlockedSteps']")
                )
                visited = tuple(
                    field_value(step, "Object")
                    for step in quest.findall("./children/node[@id='QuestVisitedSteps']")
                )
                if objective_id is None or None in unlocked or None in visited:
                    observations.append(f"Progress key {map_key!r} has a missing objective or step ID.")
                progress.append(QuestProgress(
                    map_key=map_key,
                    objective_id=objective_id,
                    unlocked_step_ids=unlocked,
                    visited_step_ids=visited,
                    quest_unlocked=bool_field(quest, "QuestUnlocked"),
                    quest_disabled=bool_field(quest, "QuestDisabled"),
                    unlocked_by_step_id=field_value(quest, "UnlockedByStepID"),
                ))

        for entry in journal.iterfind(".//node[@id='QuestCategories']/children/node[@id='QuestCategory']"):
            category = QuestCategory(field_value(entry, "QuestID"), field_value(entry, "CategoryID"))
            if category.quest_id is None or category.category_id is None:
                observations.append(f"Incomplete quest category record: {category!r}.")
            categories.append(category)

    for key, count in Counter(record.map_key for record in progress if record.map_key is not None).items():
        if count > 1:
            observations.append(f"Progress key {key!r} has {count} projected records.")

    return QuestState(
        journal_lsx=tuple(ET.tostring(journal, encoding="unicode").strip() for journal in journals),
        progress=tuple(progress),
        categories=tuple(categories),
        observations=tuple(observations),
    )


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


def world_state_inventory(world):
    quest_state = read_quest_state(world)
    markers = {
        (record.objective_id, step_id)
        for record in quest_state.progress
        for step_id in record.unlocked_step_ids
        if record.objective_id is not None and step_id is not None
    }
    return {
        "quest_state": asdict(quest_state),
        "unlocked_quest_steps": sorted(markers),
        "node_counts": dict(sorted(Counter(node.get("id", "") for node in world.iter("node")).items())),
        "attribute_counts": dict(
            sorted(Counter(field.get("id", "") for field in world.iter("attribute")).items())
        ),
    }


def inspect_save(divine, source, lslib_release=None):
    with tempfile.TemporaryDirectory(prefix="bg3-history-") as workdir:
        scratch = Path(workdir)
        save = scratch / source.name
        shutil.copyfile(source, save)
        with save.open("rb") as handle:
            checksum = hashlib.file_digest(handle, "sha256").hexdigest()

        entries = package_entries(divine, save)
        members = {entry["name"].casefold(): entry["name"] for entry in entries}
        report = {
            "save": source.name,
            "sha256": checksum,
            "decoder": {"tool": "LSLib Divine", "release": lslib_release},
            "archive": entries,
        }
        for member in ("SaveInfo.json", "meta.lsf", "Globals.lsf"):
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
    parser.add_argument(
        "--divine", type=Path, help=f"override the workspace-local LSLib {DEFAULT_LSLIB_RELEASE} executable"
    )
    parser.add_argument("--lslib-release", help="override the release label recorded in the report")
    args = parser.parse_args()

    try:
        if args.save.suffix.lower() != ".lsv":
            raise ValueError("the input must be a .lsv save")
        divine = (args.divine or DEFAULT_DIVINE).resolve()
        if not divine.is_file():
            raise ValueError(f"Divine.exe is missing at {divine}. Use --divine to specify its location.")
        release = args.lslib_release
        if release is None and divine == DEFAULT_DIVINE:
            release = DEFAULT_LSLIB_RELEASE
        report = inspect_save(divine, args.save.resolve(strict=True), release)
    except (OSError, ValueError, ET.ParseError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
