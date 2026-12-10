"""Infer quest-state routes from chronological checkpoints."""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from itertools import groupby
import json
from pathlib import Path


Step = tuple[str, str]
QuestState = frozenset[Step]
Edge = tuple[QuestState, QuestState]


@dataclass(frozen=True)
class Checkpoint:
    path: Path
    checksum: str
    saved_at: datetime
    unlocked: QuestState

    @property
    def label(self):
        return f"{self.path.stem} ({self.saved_at:%Y-%m-%d %H:%M:%S} UTC)"


@dataclass(frozen=True)
class Branch:
    before: Checkpoint
    after: Checkpoint
    candidate: Checkpoint | None


@dataclass
class QuestGraph:
    checkpoints: dict[QuestState, list[Checkpoint]] = field(default_factory=lambda: defaultdict(list))
    consecutive: set[Edge] = field(default_factory=set)
    inferred: set[Edge] = field(default_factory=set)
    branches: list[Branch] = field(default_factory=list)

    @property
    def roots(self):
        return self.checkpoints.keys() - {target for _, target in self.consecutive | self.inferred}


def build_quest_graph(checkpoints):
    """Merge equivalent states and backtrack along the current path on step loss."""
    graph = QuestGraph()
    path = []
    last_save = None
    for _, group in groupby(checkpoints, key=lambda save: save.saved_at):
        simultaneous = list(group)
        group_states = {save.unlocked for save in simultaneous}
        for save in simultaneous:
            graph.checkpoints[save.unlocked].append(save)
        if len(group_states) > 1:
            path.clear()
            last_save = None
            continue

        current = simultaneous[0]
        previous = last_save
        last_save = simultaneous[-1]
        if previous is None:
            path.append(current)
            continue

        if previous.unlocked == current.unlocked:
            continue
        if previous.unlocked < current.unlocked:
            graph.consecutive.add((previous.unlocked, current.unlocked))
        else:
            while path and not path[-1].unlocked <= current.unlocked:
                path.pop()
            candidate = path[-1] if path else None
            graph.branches.append(Branch(previous, current, candidate))
            if candidate is not None:
                if candidate.unlocked == current.unlocked:
                    continue
                graph.inferred.add((candidate.unlocked, current.unlocked))
        path.append(current)
    return graph


def write_dot(graph, output, main_name):
    """Write the graph without imposing a timeline on its nodes."""
    state_ids = {state: n for n, state in enumerate(graph.checkpoints, start=1)}
    lines = ["digraph quest_states {", "  rankdir=TB;", "  node [shape=box];",
             f"  label={json.dumps(f'{main_name}: quest states (dashed edges are inferred)', ensure_ascii=False)};"]
    for state, saves in graph.checkpoints.items():
        label = f"{saves[0].path.stem}\n{len(state)} steps, {len(saves)} saves"
        lines.append(f"  n{state_ids[state]} [label={json.dumps(label, ensure_ascii=False)}];")

    for source, target in sorted(graph.consecutive | graph.inferred,
                                 key=lambda edge: (state_ids[edge[0]], state_ids[edge[1]])):
        style = "solid" if (source, target) in graph.consecutive else "dashed"
        delta = len(target) - len(source)
        lines.append(f'  n{state_ids[source]} -> n{state_ids[target]} [label="+{delta}", style={style}];')
    output.write_text("\n".join(lines + ["}", ""]), encoding="utf-8")
