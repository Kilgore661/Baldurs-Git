# Aelwyn’s quest-state DAG prototype

Read the `.lsv` files in a folder for one main character, starting with Aelwyn. Use the existing LSLib journal reader directly on the files. The abstract input is a sequence of checkpoints, each with a saved timestamp and a set of unlocked steps identified by `(q_id, step_id)`. MySQL can remain useful for separate investigations.

## Graph and evidence

Each distinct step set is one node. All saves with that set refer to the same node, including saves made after a return to it. Keep checkpoint order while building the graph and retain the associated filenames. The graph shows observed quest routes, so its layout needs no wall-clock axis.

1. A save with the same step set as the preceding save adds no transition.
2. A strict extension of the preceding save adds a forward edge supported by consecutive readable checkpoints. That edge can represent several unlocked steps.
3. When steps disappear, walk backwards along the currently inferred path to the first state whose steps are all present in the new save. If the state matches exactly, resume at that node. If the new save extends it, add a separately marked, inferred edge. If the walk reaches the beginning without a match, start a new unresolved path.

For `abc, abc, abcd, abc, abce`, the result is `abc → abcd` and `abc → abce`. For `abc, abcd, abce`, backtracking through `abcd` yields the inferred edge `abc → abce`. Every edge adds steps, which makes cycles impossible. The graph may have multiple observed roots when a shared checkpoint is missing. A state may have more than one incoming edge when the recorded histories converge.

## Limits and checks

The prototype uses step retention as a hypothesis for ordinary play. It follows one working path and labels backtracked transitions as inferred. The graph can miss reloads that preserve the recorded step set, and steps that disappear for other reasons can look like a fork. A tied timestamp with different states breaks the path comparison because their order is unresolved. Unreadable saves leave gaps in the evidence.

Test repeated states, an explicit return to the same state, a fork with no save at the return point, and disconnected paths. Run the prototype on Aelwyn’s folder and inspect the reported branch candidates. Keep locations, inventory, buffs, and richer quest dependencies for use cases that need them.
