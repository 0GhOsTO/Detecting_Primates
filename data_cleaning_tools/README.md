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
Click a screenshot to see it full size.

<table>
<tr>
<td width="45%" valign="top"><a href="screenshots/string_gen.png"><img src="screenshots/string_gen.png" alt="Metadata String Builder" width="420"></a></td>
<td valign="top">
<h3><code>string_gen.py</code><br>Metadata String Builder</h3>
<p>Builds a correctly formatted annotation string from radio buttons and checkboxes, and copies it to the clipboard for pasting into Raven.</p>
<p><b>This file defines the allowed values</b> for every field. <code>validator.py</code> and <code>Annotation_Recheck.py</code> contain copies of those lists, so update all three together.</p>
</td>
</tr>
<tr>
<td width="45%" valign="top"><a href="screenshots/annotation_note.png"><img src="screenshots/annotation_note.png" alt="Annotation Noise Editor" width="420"></a></td>
<td valign="top">
<h3><code>annotation_note.py</code> ✏️<br>Annotation Noise Editor</h3>
<p>Steps through the selection tables in a folder. It shows the 6 fields as a chart, plus a spectrogram and audio player for the matching <code>.wav</code>.</p>
<p>Lets you edit <b>only field 5 (Noise Environment)</b>, and warns about unsaved changes on close. The spectrogram needs numpy and matplotlib.</p>
</td>
</tr>
<tr>
<td width="45%" valign="top"><a href="screenshots/annotation_rule_replacer.png"><img src="screenshots/annotation_rule_replacer.png" alt="Annotation Rule Replacer" width="420"></a></td>
<td valign="top">
<h3><code>annotation_rule_replacer.py</code> ✏️<br>Annotation Rule Replacer</h3>
<p>Applies ordered find-and-replace rules (<i>if [condition] → find X → replace with Y in field Z</i>) to every selection table in a folder, including subfolders.</p>
<ul>
<li><b>Presets:</b> <i>If No Monkey → Not-Target</i>, <i>Biotic Human</i>, <i>Biotic Gibbon</i>, <i>Biotic Muntjac</i></li>
<li><b>Checks:</b> row consistency, species sync, folder/target mismatches, monkey vs target, exactly 6 annotation fields</li>
<li><b>Fixes:</b> monkey vs Biotic Mammal, monkey vs target, trim stray underscores</li>
</ul>
</td>
</tr>
<tr>
<td width="45%" valign="top"><a href="screenshots/keyword_file_classifier_gui.png"><img src="screenshots/keyword_file_classifier_gui.png" alt="Primate Audio &amp; Annotation Classifier" width="420"></a></td>
<td valign="top">
<h3><code>keyword_file_classifier_gui.py</code> ✏️<br>Primate Audio &amp; Annotation Classifier</h3>
<p>You choose a <b>Source</b>, a <b>Filter</b> and an <b>Output</b> folder. Four stages: Scan → Isolate wav/txt pairs (setting aside duplicates and unpaired files) → Remove clips already in the Filter folder → <b>Copy</b> each pair into a category folder by annotation keyword.</p>
<ul>
<li><b>Verify Folder Layout</b> checks that each clip is in the right folder.</li>
<li><b>Sync Selection Contexts</b> compares selection tables against the filter copies.</li>
<li><b>Reports:</b> <code>filtered_out_summary.csv</code>, <code>layout_verification_report.csv</code>, <code>context_sync_report.csv</code></li>
</ul>
</td>
</tr>
<tr>
<td width="45%" valign="top"><a href="screenshots/keyword_file_mover_gui.png"><img src="screenshots/keyword_file_mover_gui.png" alt="Selection Table Keyword Mover" width="420"></a></td>
<td valign="top">
<h3><code>keyword_file_mover_gui.py</code> ✏️<br>Selection Table Keyword Mover</h3>
<p>Searches selection tables for keywords, using OR or AND matching, across either the whole file or only the Annotation column (optionally case-sensitive).</p>
<p><b>Moves</b> matching wav/txt pairs to a destination folder. It can also find target clips sitting in a "Negative" folder and offer to move them to the correct "Positive" folder.</p>
</td>
</tr>
<tr>
<td width="45%" valign="top"><a href="screenshots/random_pair_mover_gui.png"><img src="screenshots/random_pair_mover_gui.png" alt="Random Pair File Mover &amp; Copier" width="420"></a></td>
<td valign="top">
<h3><code>random_pair_mover_gui.py</code> ✏️<br>Random Pair File Mover &amp; Copier</h3>
<p>You add one or more source folders and set how many pairs to sample from each. It then randomly <b>copies or moves</b> wav/txt pairs to a destination folder.</p>
<p>It can keep or flatten the folder structure, with a rename/overwrite/skip setting for name clashes. Used to build training and test subsets.</p>
</td>
</tr>
<tr>
<td width="45%" valign="top"><a href="screenshots/duplicate_viewer_gui.png"><img src="screenshots/duplicate_viewer_gui.png" alt="Duplicate Viewer" width="420"></a></td>
<td valign="top">
<h3><code>duplicate_viewer_gui.py</code> ✏️<br>Duplicate Viewer</h3>
<p>Finds files with the same name anywhere under a folder and groups them by base name, listing every copy with its path, size and date.</p>
<p>Previews each copy (a spectrogram for <code>.wav</code>, the text for <code>.txt</code>), and the unwanted copy can be <b>deleted</b>.</p>
</td>
</tr>
</table>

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
