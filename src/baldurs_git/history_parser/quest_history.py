"""Compare recorded quest progress across the saves in Aelwyn's campaign."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from itertools import pairwise
from pathlib import Path
from subprocess import TimeoutExpired
import sys
from xml.etree.ElementTree import ParseError

from .probe_all_saves import DEFAULT_SAVE_ROOT, inspect_journal
from .quest_dag import Checkpoint, build_quest_graph, write_dot


AELWYN_NAMES = {"aelwen", "aelwyn"}


def read_checkpoint(path, leaders):
    summary, steps, observations = inspect_journal(path)
    if (summary["leader_name"] or "").casefold() not in leaders:
        return None
    if observations:
        raise ValueError(" ".join(observations))
    if not summary["save_time"]:
        raise ValueError("missing embedded save time")
    saved_at = datetime.fromtimestamp(int(summary["save_time"]), tz=timezone.utc)
    unlocked = frozenset((q_id, step_id) for q_id, _, step_id in steps)
    return Checkpoint(path, summary["sha256"], saved_at, unlocked)


def describe_steps(steps):
    return ", ".join(f"{q_id}/{step_id}" for q_id, step_id in sorted(steps))


def report_history(checkpoints, graph, main_name):
    counts = Counter()
    for before, after in pairwise(checkpoints):
        if before.saved_at == after.saved_at:
            counts["tied"] += 1
        elif before.unlocked == after.unlocked:
            counts["same"] += 1
        elif before.unlocked < after.unlocked:
            counts["extends"] += 1
        else:
            counts["loss"] += 1

    print(f"\n{len(checkpoints)} distinct {main_name} checkpoints with usable journals.")
    print(f"Consecutive checkpoints: {counts['extends']} gained steps, {counts['same']} had identical step sets, "
          f"{counts['loss']} lost steps, {counts['tied']} had tied timestamps.")
    print(f"Quest graph: {len(graph.checkpoints)} states, {len(graph.consecutive)} consecutive transitions, "
          f"{len(graph.inferred - graph.consecutive)} transitions only inferred by backtracking, "
          f"observed roots: {len(graph.roots)}.")
    for branch in graph.branches:
        before, after, candidate = branch.before, branch.after, branch.candidate
        lost = before.unlocked - after.unlocked
        gained = after.unlocked - before.unlocked
        print(f"\n{before.label} -> {after.label}")
        print(f"  Lost {len(lost)} steps across {len({q_id for q_id, _ in lost})} quest records. Gained {len(gained)}.")
        if len(lost) <= 3:
            print(f"  Lost steps: {describe_steps(lost)}")
        if candidate:
            print(f"  Candidate branch point on the preceding path: {candidate.label}")
        else:
            print("  No compatible checkpoint on the preceding path.")


def report_quest(checkpoints, q_id):
    print(f"\nRecorded changes for {q_id}:")
    previous = frozenset()
    for checkpoint in checkpoints:
        current = frozenset(step for step in checkpoint.unlocked if step[0] == q_id)
        if current != previous:
            print(f"  {checkpoint.label}")
            if current - previous:
                print(f"    Added: {describe_steps(current - previous)}")
            if previous - current:
                print(f"    Missing since the previous checkpoint: {describe_steps(previous - current)}")
        previous = current
    if not any(q_id == quest for save in checkpoints for quest, _ in save.unlocked):
        print("  No unlocked steps found for that quest ID.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, help="folder containing saves")
    parser.add_argument("--main", default="Aelwyn", help="saved leader to include (default: Aelwyn)")
    parser.add_argument("--jobs", type=int, default=4, help="parallel save reads (default: 4)")
    parser.add_argument("--quest", metavar="Q_ID", help="also show changes for one internal quest ID")
    parser.add_argument("--dot", type=Path, help="write the quest-state DAG as Graphviz DOT")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be at least 1")
    if args.dot and args.dot.suffix.lower() != ".dot":
        parser.error("--dot must name a .dot file")
    root = (args.directory or DEFAULT_SAVE_ROOT).resolve()
    if not root.is_dir():
        parser.error(f"save directory does not exist: {root}")
    main_key = args.main.strip().casefold()
    if not main_key:
        parser.error("--main must name a saved leader")
    leaders = AELWYN_NAMES if main_key in AELWYN_NAMES else {main_key}

    paths = sorted(path for path in root.rglob("*.lsv") if path.is_file() and (
        args.directory is not None
        or any(part.split("-", 1)[0].casefold() in leaders
               for part in path.relative_to(root).parts[:-1])
    ))
    if not paths:
        parser.error(f"no matching .lsv files found under {root}")
    print(f"Reading quest journals from {len(paths)} saves", flush=True)
    checkpoints = []
    skipped = 0
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        pending = {pool.submit(read_checkpoint, path, leaders): path for path in paths}
        for done, future in enumerate(as_completed(pending), start=1):
            try:
                if checkpoint := future.result():
                    checkpoints.append(checkpoint)
            except (OSError, ValueError, OverflowError, ParseError, TimeoutExpired) as error:
                skipped += 1
                print(f"Skipped {pending[future].name}: {error}", file=sys.stderr, flush=True)
            if done % 10 == 0 or done == len(paths):
                print(f"Read {done}/{len(paths)} saves", flush=True)

    if not checkpoints:
        parser.exit(1, f"No usable quest journals for {args.main}.\n")
    if skipped:
        print(f"{skipped} skipped saves leave gaps in the comparison.")
    by_checksum = {}
    for save in sorted(checkpoints, key=lambda save: (save.saved_at, save.path)):
        by_checksum.setdefault(save.checksum, save)
    unique = list(by_checksum.values())
    graph = build_quest_graph(unique)
    report_history(unique, graph, args.main)
    if args.quest:
        report_quest(unique, args.quest)
    if args.dot:
        try:
            write_dot(graph, args.dot, args.main)
        except OSError as error:
            parser.exit(1, f"Could not write graph to {args.dot}: {error}\n")
        print(f"Graph: {args.dot}")
    return int(skipped > 0)


if __name__ == "__main__":
    raise SystemExit(main())
