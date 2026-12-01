"""Run the read-only QuestState probe on every .lsv file under a save directory."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from pathlib import Path
from subprocess import TimeoutExpired
from time import perf_counter
from xml.etree.ElementTree import ParseError

from ..save_state.probe_save import DEFAULT_DIVINE, DEFAULT_LSLIB_RELEASE, inspect_save


DEFAULT_SAVE_ROOT = (
    Path.home() / "AppData" / "Local" / "Larian Studios" / "Baldur's Gate 3"
    / "PlayerProfiles" / "Public" / "Savegames" / "Story"
)
SAVE_COLUMNS = (
    "relative_path", "sha256", "leader_name", "game_id", "game_session_id", "save_time",
    "game_version", "progress_entry_count", "category_count", "unlocked_step_count",
    "visited_step_count", "unmatched_map_key_count", "status", "diagnostic",
)
STEP_COLUMNS = ("relative_path", "map_key", "objective_id", "step_id")


def inspect_journal(save: Path):
    report = inspect_save(DEFAULT_DIVINE, save, DEFAULT_LSLIB_RELEASE)
    globals_report = report["Globals.lsf"]
    if globals_report is None:
        raise ValueError("The archive has no Globals.lsf member.")
    state = globals_report["quest_state"]
    if not state["journal_lsx"]:
        raise ValueError("Globals.lsf has no decoded Journal region.")
    metadata = {field["id"]: field.get("value") for field in (report["meta.lsf"] or ())
                if field["node"] == "MetaData"}
    progress = state["progress"]
    categories = state["categories"]
    observations = state["observations"]
    steps = [(entry["map_key"], entry["objective_id"], step_id)
             for entry in progress for step_id in entry["unlocked_step_ids"]]
    map_keys = {entry["map_key"] for entry in progress if entry["map_key"] is not None}
    category_ids = {entry["quest_id"] for entry in categories}
    summary = {
        "sha256": report["sha256"],
        "leader_name": metadata.get("LeaderName"),
        "game_id": metadata.get("GameID"),
        "game_session_id": metadata.get("GameSessionID"),
        "save_time": metadata.get("SaveTime"),
        "game_version": (report["SaveInfo.json"] or {}).get("Game Version"),
        "progress_entry_count": len(progress),
        "category_count": len(categories),
        "unlocked_step_count": len(steps),
        "visited_step_count": sum(len(entry["visited_step_ids"]) for entry in progress),
        "unmatched_map_key_count": len(map_keys - category_ids),
        "status": "observations" if observations else "ok",
        "diagnostic": "\n".join(observations),
    }
    return summary, steps, observations


def write_reports(directory, results):
    save_csv = directory / "quest-state-saves.csv"
    step_csv = directory / "quest-state-steps.csv"
    with save_csv.open("w", encoding="utf-8-sig", newline="") as save_file, \
         step_csv.open("w", encoding="utf-8-sig", newline="") as step_file:
        save_writer = csv.DictWriter(save_file, fieldnames=SAVE_COLUMNS)
        step_writer = csv.writer(step_file)
        save_writer.writeheader()
        step_writer.writerow(STEP_COLUMNS)
        for path, (summary, steps) in sorted(results.items()):
            save_writer.writerow({"relative_path": path, **summary})
            step_writer.writerows((path, *step) for step in steps)
    return save_csv, step_csv


def main() -> int:
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=DEFAULT_SAVE_ROOT,
                        help="save directory, defaults to the local BG3 Story folder")
    parser.add_argument("--jobs", type=int, default=4, help="parallel inspections (default: 4)")
    parser.add_argument("--output-dir", type=Path, default=Path.cwd(),
                        help="where to write the two CSVs (default: current directory)")
    args = parser.parse_args()

    if args.jobs < 1:
        parser.error("--jobs must be at least 1")
    if not DEFAULT_DIVINE.is_file():
        parser.error(f"Divine.exe is missing at {DEFAULT_DIVINE}")
    root = args.directory.resolve()
    if not root.is_dir():
        parser.error(f"save directory does not exist: {root}")
    saves = sorted(path for path in root.rglob("*") if path.suffix.lower() == ".lsv" and path.is_file())
    if not saves:
        parser.error(f"no .lsv files found under {root}")
    output_dir = args.output_dir.resolve()
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        parser.error(f"cannot prepare the CSV output directory: {error}")

    print(f"Inspecting {len(saves)} saves under {root}", flush=True)
    failed = 0
    flagged = 0
    results = {}
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        pending = {pool.submit(inspect_journal, save): save for save in saves}
        for done, future in enumerate(as_completed(pending), start=1):
            name = pending[future].relative_to(root).as_posix()
            try:
                summary, steps, observations = future.result()
            except (OSError, ValueError, ParseError, TimeoutExpired) as error:
                failed += 1
                print(f"FAILED {name}: {error}", flush=True)
                summary = {"status": "failed", "diagnostic": str(error)}
                steps = []
            else:
                if observations:
                    flagged += 1
                    print(f"OBSERVATIONS {name}", flush=True)
                    for observation in observations:
                        print(f"  {observation}", flush=True)
            results[name] = (summary, steps)
            if done % 10 == 0 and done < len(saves):
                print(f"Checked {done}/{len(saves)}", flush=True)

    try:
        for path in write_reports(output_dir, results):
            print(f"CSV: {path}")
    except OSError as error:
        parser.exit(1, f"{parser.prog}: could not write the CSV reports: {error}\n")
    print(f"Done: {len(saves) - failed}/{len(saves)} journals read, "
          f"{failed} failed, {flagged} with structural observations.")
    print(f"Total wall-clock time: {perf_counter() - started:.1f} seconds")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
