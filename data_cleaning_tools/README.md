# Data Cleaning Tools

Tools for writing, checking, fixing and organising the annotations on the 3-second primate clips.

Every clip is a `.wav` file paired with a **Raven selection table** (`.txt`). The table's
`Annotation` column holds one comma-separated string with **6 fields**:

```
Target, Abiotic, Biotic, Species, Noise, Notes
```

| # | Field | Example values |
|---|---|---|
| 1 | Target | `Target`, `Not-Target` |
| 2 | Abiotic | `NA`, `Abiotic_Abiotic Rain`, `Abiotic_Abiotic Chainsaw`, … |
| 3 | Biotic | `NA`, `Biotic_Biotic Bird_Biotic Insect`, … |
| 4 | Species | `Hylobates albibarbis_Bornean white-bearded gibbon`, `Pongo pygmaeus wurmbii_Bornean orangutan`, `Presbytis rubicunda_Red leaf monkey`, `Unknown Bird`, … |
| 5 | Noise | `NA`, `Overlap`, `Clipping`, `Loud`, … |
| 6 | Notes | free text |

> ✏️ = the tool **changes, moves or deletes files**. Back up your data before running it.
> Tools without ✏️ only read files and write a separate report.

---

## Workflow

```
string_gen.py  ──►  annotate in Raven  ──►  validator.py / Annotation_Recheck.py
                                                  │ errors?
                                                  ▼
                 annotation_rule_replacer.py / annotation_note.py / nullifyer.py
                                                  │
                                                  ▼
   keyword_file_classifier_gui.py / keyword_file_mover_gui.py / duplicate_viewer_gui.py
                                                  │
                                                  ▼
                random_pair_mover_gui.py   (sample training / test sets)
                                                  │
                                                  ▼
   csv_creator.py → distinct_values.py   ·   model_training_time_inventory.mjs → build_rainforest_csv.py
```

---

## GUI tools

All GUIs use Tkinter, which comes with Python. Start one with `python <tool>.py`.

### `string_gen.py` — Metadata String Builder

Builds a correctly formatted annotation string from radio buttons and checkboxes, and copies
it to the clipboard for pasting into Raven. **This file defines the allowed values** for every
field. `validator.py` and `Annotation_Recheck.py` contain copies of those lists, so update all
three together.

![Metadata String Builder](screenshots/string_gen.png)

### `annotation_note.py` ✏️ — Annotation Noise Editor

Steps through the selection tables in a folder. It shows the 6 fields as a chart, plus a
spectrogram and audio player for the matching `.wav`, and lets you edit **only field 5 (Noise
Environment)**. It warns about unsaved changes on close. The spectrogram needs numpy and
matplotlib.

![Annotation Noise Editor](screenshots/annotation_note.png)

### `annotation_rule_replacer.py` ✏️ — Annotation Rule Replacer

Applies ordered find-and-replace rules (*if [condition] → find X → replace with Y in field Z*)
to every selection table in a folder, including subfolders.

- **Presets:** *If No Monkey → Not-Target*, *Biotic Human*, *Biotic Gibbon*, *Biotic Muntjac*
- **Checks:** row consistency, species sync, folder/target mismatches, monkey vs target,
  exactly 6 annotation fields
- **Fixes:** monkey vs Biotic Mammal, monkey vs target, trim stray underscores

![Annotation Rule Replacer](screenshots/annotation_rule_replacer.png)

### `keyword_file_classifier_gui.py` ✏️ — Primate Audio & Annotation Classifier

You choose a **Source**, a **Filter** and an **Output** folder. The tool runs four stages:
Scan → Isolate wav/txt pairs (setting aside duplicates and unpaired files) → Remove clips
already in the Filter folder → **Copy** each pair into a category folder by annotation keyword.

- **Verify Folder Layout** checks that each clip is in the right folder.
- **Sync Selection Contexts** compares selection tables against the filter copies.
- **Reports** saved to the output folder: `filtered_out_summary.csv`,
  `layout_verification_report.csv`, `context_sync_report.csv`.

![Primate Audio & Annotation Classifier](screenshots/keyword_file_classifier_gui.png)

### `keyword_file_mover_gui.py` ✏️ — Selection Table Keyword Mover

Searches selection tables for keywords, using OR or AND matching, across either the whole file
or only the Annotation column (optionally case-sensitive). It **moves** matching wav/txt pairs
to a destination folder. It can also find target clips sitting in a "Negative" folder and offer
to move them to the correct "Positive" folder.

![Selection Table Keyword Mover](screenshots/keyword_file_mover_gui.png)

### `random_pair_mover_gui.py` ✏️ — Random Pair File Mover & Copier

You add one or more source folders and set how many pairs to sample from each. It then randomly
**copies or moves** wav/txt pairs to a destination folder, either keeping or flattening the folder
structure, with a rename/overwrite/skip setting for name clashes. It is used to build training
and test subsets.

![Random Pair File Mover & Copier](screenshots/random_pair_mover_gui.png)

### `duplicate_viewer_gui.py` ✏️ — Duplicate Viewer

Finds files with the same name anywhere under a folder and groups them by base name. It lists
every copy with its path, size and date, and previews each one: a spectrogram for `.wav`, the
text for `.txt`. The unwanted copy can be **deleted**.

![Duplicate Viewer](screenshots/duplicate_viewer_gui.png)

---

## Command-line tools

| Script | What it does | Output | Usage |
|---|---|---|---|
| `validator.py` | Checks every annotation against the allowed values and prints the errors per file, then pass/fail | terminal only | `python validator.py <file or folder>` |
| `Annotation_Recheck.py` | Collects selection tables into a readable Markdown report with one table per file | `annotation_recheck_summary.md` | `python Annotation_Recheck.py <folder>` |
| `nullifyer.py` ✏️ | Resets the Noise field (5) to `NA` | edits `.txt` in place | `python nullifyer.py <path> --dry-run` / `--backup` |
| `csv_creator.py` | Combines all selection tables into one CSV with the 6 fields as columns | `aggregated_selections.csv` | `python csv_creator.py <folder> [output.csv]` |
| `table_gen.py` | Same as above, plus metadata read from the filename (species, confidence, score bin, recorder, date, time, offsets) | `aggregated_selections.md` | `python table_gen.py <folder>` |
| `distinct_values.py` | Lists the unique values in each column of a CSV | `distinct_values_summary.csv`, `distinct_values_by_column.csv` | `python distinct_values.py <file.csv>` |
| `build_rainforest_csv.py` | Indexes `Rainforest_Data/`: wav↔txt pairing, station, study area, recording time, annotation, primates present, rain, power density | `rainforest_data_files.csv` | `python build_rainforest_csv.py -i <Rainforest_Data> -o <out.csv>` |

### Node.js helper

| Script | What it does | Output |
|---|---|---|
| `model_training_time_inventory.mjs` | Lists every file under `model_training/` with its timestamps. `build_rainforest_csv.py` reads the result | `model_training_file_times.csv` |

Run it with `node model_training_time_inventory.mjs`.

---

## Requirements

- Python 3 with Tkinter (included in the standard Windows and macOS installers)
- Optional, for spectrograms in the GUIs: `pip install numpy matplotlib`
- Node.js, only for `model_training_time_inventory.mjs`

## Known issues

- `build_rainforest_csv.py` falls back to hard-coded `/Users/knottlab/...` paths when
  `-i`/`-o` are not given. Pass the paths explicitly on other machines.
- The allowed-value lists are copied between `string_gen.py`, `validator.py` and
  `Annotation_Recheck.py`, so update all three together.
- The GUIs were designed on macOS. They also run on Windows (screenshots above), but fonts and
  spacing differ slightly.
