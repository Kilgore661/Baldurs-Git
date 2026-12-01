# BG3 QuestState Initial Findings

The provisional `QuestState` view fit all five sampled Aelwen saves. The read-only probe decoded each journal, retained it as LSX, and projected the progress and category records. The typed view’s counts for progress entries, category records, and unlocked and visited steps matched the decoded journal in every save. All five source checksums matched after inspection. [Investigation proposal](quest-state-proposal.md) · [Save probe](../probe_save.py)

## Sample and results

The sample includes the first, last, and three roughly evenly spaced saves by Windows last-write time among the 97 save paths labelled Aelwen. All five reported game version `4.1.1.7631656`. They were decoded with LSLib `1.20.4`.

| Save | Progress entries | Category records | Unlocked steps | Progress keys without an exact category `QuestID` match |
|---|---:|---:|---:|---:|
| `Chapel Entrance - 2h 22m.lsv` | 5 | 2 | 11 | 3 |
| `Underdark - 24h 11m.lsv` | 42 | 10 | 144 | 32 |
| `AutoSave_61.lsv` | 68 | 40 | 317 | 28 |
| `QuickSave_90.lsv` | 72 | 45 | 372 | 27 |
| `Dead End.lsv` | 79 | 52 | 398 | 27 |

Each save contained one `Journal` region. Each `QuestsProgress` entry held one `Quest` record, and the projected IDs and boolean fields were present. Within each record, the unlocked and visited step ID sequences matched exactly in this sample. The view keeps the two sequences separately. The full journal includes other records such as dialogue logs and recipes, which remain visible in the preserved LSX.

Each sampled save had a different `GameID` despite the shared Aelwen label. This sample establishes the fit of the journal structure across Aelwen saves. The meaning of the ID variation remains open.

## Interpretation and open questions

Larian documents that a quest can have objectives and named steps, and that accepting a quest, unlocking a step, and closing a quest are distinct engine operations. The save exposes its own progress map keys, objective IDs, and step lists. The sample leaves open why some keys have no category entry, whether visited and unlocked steps can diverge, and how saved fields such as `QuestDisabled` change on closure. A controlled before-and-after save pair would be needed to test those behaviours. [Larian’s journal structure](https://docs.baldursgate3.game/index.php?title=Journal_Structure_Overview) · [Larian’s journal scripting calls](https://docs.baldursgate3.game/index.php?title=Journal:_Osiris_Calls)

## Reproducing the inspection

After [setting up the probes](../../../../README.md#running-the-probes), run the command from the workspace root with the path to a save. It uses LSLib `1.20.4` from `.tools/lslib/1.20.4/Packed/Tools/Divine.exe` by default. For a fresh checkout, unpack that upstream release at this location or pass `--divine` and `--lslib-release` for an existing installation. The JSON report includes the release label, the save’s full SHA-256, and the journal under `Globals.lsf.quest_state`.

```powershell
python -m baldurs_git.save_state.probe_save 'C:\path\to\Dead End.lsv'
```

The save checksums below follow the table order.

```text
3f624514793e5e7f9ccda6b338114524471a2744e23b6a85ca8754f5975bba7d
a6ddc35a7d7ff3ed4374915f2714fbf7a1db87086ed69fb691908d6ab33bc0a6
c0ed5937374269455881f482223ebc928efacc5db4c9438246aa25d3da4e753a
518cc696407c8be74b9a924d034bf73de72a4505f0f85e43a3437d4b9318c631
f047919c89d5a5842094a6050e3cb25ae989e8d54bb7efeadf1fac5cf70e3487
```
