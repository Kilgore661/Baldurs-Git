"""Compare recorded quest progress across the saves in Aelwyn's campaign."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from itertools import count, pairwise
from pathlib import Path
import re
import shutil
from subprocess import run, TimeoutExpired
import sys
from xml.etree.ElementTree import ParseError

from .probe_all_saves import DEFAULT_SAVE_ROOT, inspect_journal
from .quest_dag import Checkpoint, build_quest_graph, format_dot


AELWYN_NAMES = {"aelwen", "aelwyn"}
REPORTS_DIR = Path(__file__).resolve().parents[3] / "reports"


def write_graphs(graph, main_name, output, dot):
    dot_source = format_dot(graph, main_name).encode("utf-8")
    rendered = run([dot, "-Tsvg"], input=dot_source, capture_output=True, timeout=60)
    if rendered.returncode:
        raise ValueError(rendered.stderr.decode("utf-8", errors="replace").strip()
                         or f"Graphviz exited with code {rendered.returncode}")

    output.parent.mkdir(parents=True, exist_ok=True)
    for number in count(1):
        dot_path = output if number == 1 else output.with_name(f"{output.stem}-{number}{output.suffix}")
        svg_path = dot_path.with_suffix(".svg")
        try:
            dot_file = dot_path.open("xb")
        except FileExistsError:
            continue
        created = [dot_path]
        try:
            with dot_file, svg_path.open("xb") as svg_file:
                created.append(svg_path)
                dot_file.write(dot_source)
                svg_file.write(rendered.stdout)
        except OSError as error:
            for path in created:
                path.unlink()
            if isinstance(error, FileExistsError):
                continue
            raise
        return dot_path, svg_path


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
    parser.add_argument("--dot", type=Path, help="base path for DOT and SVG (default: dated files under reports/)")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be at least 1")
    if args.dot and args.dot.suffix.lower() != ".dot":
        parser.error("--dot must name a .dot file")
    dot = shutil.which("dot")
    if not dot:
        parser.error("Graphviz dot is required to render the SVG. Add it to PATH and rerun.")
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
    leader_slug = re.sub(r"[^\w-]+", "-", main_key).strip("-") or "campaign"
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%S-%fZ")
    output = args.dot or REPORTS_DIR / f"{leader_slug}-quest-dag-{timestamp}.dot"
    try:
        dot_path, svg_path = write_graphs(graph, args.main, output.absolute(), dot)
    except (OSError, ValueError, TimeoutExpired) as error:
        parser.exit(1, f"Could not export graph: {error}\n")
    print(f"DOT: {dot_path}")
    print(f"SVG: {svg_path}")
    return int(skipped > 0)


if __name__ == "__main__":
    raise SystemExit(main())
