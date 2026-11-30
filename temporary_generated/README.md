# Annotation summary CSVs

Three files that summarise every Raven annotation in `Rainforest_Data`. Two scripts in
`Tools_Generate_Annotate_Data/` created them, in this order:

```
Raven selection tables (.txt)
        │  csv_creator.py
        ▼
ORR_Validation_Set_aggregated.csv
        │  distinct_values.py
        ▼
distinct_values_summary.csv  +  distinct_values_by_column.csv
```

Nothing in the training pipeline reads these files. They are reference outputs.

---

## `ORR_Validation_Set_aggregated.csv`

**Made by:** `csv_creator.py <folder of selection tables> ORR_Validation_Set_aggregated.csv`.
Without the second argument, the script names its output `aggregated_selections.csv`.

**Contents:** every annotation in one table. The 6-field annotation string is split into columns:

| Column | Meaning |
|---|---|
| `File Name` | Selection-table file (one per 3-second clip) |
| `Selection`, `View` | Raven selection ID and view (`Waveform 1` / `Spectrogram 1`) |
| `Target` | `Target` / `Not-Target` |
| `Abiotic`, `Biotic` | Background sound sources |
| `Species` | Species heard in the clip |
| `Noise`, `Notes` | Audio-quality flags and free-text notes |

- 7,284 rows = **3,642 annotated clips × 2 views**. Each clip appears twice with the same annotation.
- **The name is misleading.** The file covers *all* annotated clips (GIB, ORR, RLM and negatives),
  not just orangutan. Only 605 of the 3,642 clips contain an orangutan.

## `distinct_values_summary.csv`

**Made by:** `distinct_values.py ORR_Validation_Set_aggregated.csv`

**Contents:** one row per column of the aggregated file, with the columns
`Column Name, Distinct Count, Distinct Values`. All the unique values are joined by `; ` in one cell.

| Column | Distinct values |
|---|---|
| File Name | 3,642 |
| Target | 2 |
| Abiotic | 31 |
| Biotic | 39 |
| Species | 287 |
| Noise | 31 |
| Notes | 103 |

## `distinct_values_by_column.csv`

**Made by:** the same `distinct_values.py` run.

**Contents:** the same information laid out for reading in Excel. Row 1 has the column names,
row 2 has "N distinct values", and from row 3 down each column lists its unique values.

---

## Why these files exist

They were used to audit the annotation vocabulary. They exposed inconsistent labels, such as
`NA` vs `Na`, typos like `Simultaenous`, and many Species and Noise combinations. Those findings
led to the cleanup tools `validator.py`, `annotation_rule_replacer.py` and `nullifyer.py`.

To regenerate them (run from `Tools_Generate_Annotate_Data/`):

```bash
python csv_creator.py <path/to/Rainforest_Data> ORR_Validation_Set_aggregated.csv
python distinct_values.py ORR_Validation_Set_aggregated.csv
```

`distinct_values.py` writes its two outputs to the current working directory.
