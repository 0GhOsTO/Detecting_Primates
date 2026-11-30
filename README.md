# Detecting Primates

Research code and supporting material for detecting three Bornean primates in passive acoustic
monitoring (PAM) recordings with custom-trained BirdNET classifiers:

| Code | Species |
|---|---|
| **GIB** | Bornean white-bearded gibbon (*Hylobates albibarbis*) |
| **ORR** | Bornean orangutan (*Pongo pygmaeus wurmbii*) |
| **RLM** | Red leaf monkey (*Presbytis rubicunda*) |

The recordings come from three study areas: **Hutan Desa**, **Cabang Panti** and **Rangkong**.
Each training clip is 3 seconds long: a `.wav` file paired with a Raven selection table (`.txt`)
that holds its annotation.

---

## Repository layout

```
Detecting_Primates/
├── data_cleaning_tools/    Annotation tools: write, check, fix and organise clips
│   └── screenshots/        Startup screen of each GUI tool
├── temporary_generated/    Summary CSVs produced by the tools
├── UROP_Presentation/      UROP presentation slides and PDF
├── random/                 Miscellaneous reference files
├── site_map/               (empty) - will include the .html files that show where the data were collected. 
└── terminated/             (empty) - Python file that tried to do something, but decided not to use it. 
```

---

## Folders

### `data_cleaning_tools/`

The tools used to prepare the annotated dataset. All are written in Python; the GUIs use Tkinter.
**See [`data_cleaning_tools/README.md`](data_cleaning_tools/README.md)** for a description of
every tool, with screenshots.

| Group | Files |
|---|---|
| **GUI tools** (7) | `string_gen.py`, `annotation_note.py`, `annotation_rule_replacer.py`, `keyword_file_classifier_gui.py`, `keyword_file_mover_gui.py`, `random_pair_mover_gui.py`, `duplicate_viewer_gui.py` |
| **Command-line tools** (7) | `validator.py`, `Annotation_Recheck.py`, `nullifyer.py`, `csv_creator.py`, `table_gen.py`, `distinct_values.py`, `build_rainforest_csv.py` |
| **Node.js helper** | `model_training_time_inventory.mjs`: builds a timestamp list of the data files (only an unused fallback for `build_rainforest_csv.py`) |
| **Setup** | `requirements.txt`: numpy and matplotlib, optional, for the spectrogram views |
| **Leftover outputs** | `aggregated_selections.csv` (output of `csv_creator.py` from an early set of 1,628 annotation rows), `trained_data.csv` (identical copy), `layout_verification_report.csv` (report from `keyword_file_classifier_gui.py`) |
| **Screenshots** | `screenshots/`: one PNG per GUI tool |

### `temporary_generated/`

Summary tables made by the data-cleaning tools from the full annotated dataset
(3,642 clips). **See [`temporary_generated/README.md`](temporary_generated/README.md).**

| File | Made by | Contents |
|---|---|---|
| `ORR_Validation_Set_aggregated.csv` | `csv_creator.py` | Every annotation in one table, with the 6 annotation fields as columns. Despite the name, it covers all species, not only orangutan. |
| `distinct_values_summary.csv` | `distinct_values.py` | Number of unique values in each column, with the values listed |
| `distinct_values_by_column.csv` | `distinct_values.py` | The same, laid out one column per field for reading in Excel |

These files were used to audit the annotation vocabulary: finding typos and inconsistent labels
before cleanup.

### `UROP_Presentation/`

| File | Contents |
|---|---|
| `Cho.Andrew.pptx` | UROP presentation slides |
| `Andrew.Cho.pdf` | PDF version of the presentation material |

### `random/`

Reference files that don't belong to any one stage.

| File | Contents |
|---|---|
| `Research_Schedule.pdf` | Research schedule |
| `GIB_conf0.709_bin0.7-0.8_..._81.0s.Table.1.selections.txt` | One example Raven selection table, showing the annotation format |

### `site_map/`, `temp/`, `terminated/`

These are currently empty. Git does not store empty folders, so they don't appear on GitHub
until they contain files.

---

## Annotation format

Every selection table's `Annotation` column holds one comma-separated string with 6 fields.
Multiple values inside one field are joined with `_`.

```
Target, Abiotic, Biotic, Species, Noise, Notes
```

Example from `random/`:

```
Not-Target, Abiotic_Abiotic Rain, Biotic_Biotic Bird_Biotic Insect_Biotic Mammal, Hylobates albibarbis_Bornean white-bearded gibbon_Muntiacus atherodes_Bornean yellow muntjac_Unknown insect_Biotic Ugga, Overlap, NA
```

Allowed values for each field are defined in `data_cleaning_tools/string_gen.py`.

---

## Not in this repository

- **Audio clips and annotations** (several GB): too large and not for public distribution.
- **Recorder GPS coordinates**: withheld because they reveal where endangered species live.
- **Model training, trained models and evaluation**: not yet added to this repository.
