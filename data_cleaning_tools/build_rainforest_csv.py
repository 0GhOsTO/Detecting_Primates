#!/usr/bin/env python3
"""
Rainforest Data CSV Builder

Recursively scans the Rainforest_Data directory for all files and generates a CSV report.
- Column 1: file_name
- Column 2: relative_path (Path beneath Rainforest_Data)
- Column 3: file_type (.wav, .txt, etc.)
- Column 4: paired_file_name (For .wav files, names the corresponding .txt annotation file;
            for .txt files, names the corresponding .wav audio file it annotates)
- Column 5: station_id (Direct parent directory for media files)
- Column 6: study_area (Hutan Desa, Cabang Panti, or Rangkong)
- Column 7: locality (Hutan Desa locality; N/A for other study areas)
- Column 8: recorded_at (YYYY-MM-DD HH:MM)
- Column 9: annotation (Entire annotation string from .txt selection table. For .wav files: N/A)
- Column 10: primates (For .txt files: detects GIB, RLM, ORR, or None. For .wav files: marked as N/A)
- Column 11: rain (For .txt files: Yes if rain annotated, No otherwise. For .wav files: N/A)
- Column 12: avg_power_density_db_fs_hz (Extracted from .txt selection table. For .wav files: N/A)
"""

import os
import sys
import csv
import re
import argparse

# ANSI Terminal Colors
COLOR_RESET = "\033[0m"
COLOR_BOLD = "\033[1m"
COLOR_GREEN = "\033[32m"
COLOR_RED = "\033[31m"
COLOR_YELLOW = "\033[33m"
COLOR_CYAN = "\033[36m"

# Regex pattern for timestamp extraction: YYYYMMDD_HHMMSS
DATETIME_PATTERN = re.compile(r"(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})")

def print_progress_bar(iteration, total, length=40):
    """Prints a dynamic text-based progress bar to the terminal."""
    if total <= 0:
        return
    percent = 100 * (iteration / float(total))
    filled_length = int(length * iteration // total)
    bar = '=' * filled_length + '-' * (length - filled_length)
    sys.stdout.write(f'\rProgress: |{bar}| {percent:.1f}% ({iteration}/{total} files)')
    sys.stdout.flush()

def extract_stem(filename):
    """
    Extracts the base stem of a file for matching audio (.wav) and annotation (.txt).
    Handles standard filenames and Raven selection table format (*.Table.1.selections.txt).
    """
    if filename.endswith(".wav"):
        return filename[:-4], ".wav"
    elif filename.endswith(".Table.1.selections.txt"):
        return filename[:-len(".Table.1.selections.txt")], ".txt"
    elif filename.endswith(".txt"):
        return filename[:-4], ".txt"
    else:
        ext = os.path.splitext(filename)[1].lower()
        return filename, ext if ext else "unknown"

def detect_primates(text_content):
    """
    Scans selection table text content for primate species.
    - Gibbon -> GIB
    - Red Leaf Monkey -> RLM
    - Pongo (Orangutan) -> ORR
    Returns 'None' if no target primates are present.
    """
    if not text_content:
        return "None"
    content_lower = text_content.lower()
    has_gib = ("gibbon" in content_lower or "hylobates" in content_lower)
    has_rlm = ("red leaf" in content_lower or "presbytis" in content_lower or "rubicunda" in content_lower)
    has_orr = ("pongo" in content_lower or "orangutan" in content_lower or "pygmaeus" in content_lower or "pygameus" in content_lower)
    
    found = []
    if has_gib:
        found.append("GIB")
    if has_rlm:
        found.append("RLM")
    if has_orr:
        found.append("ORR")
        
    if not found:
        return "None"
    return ", ".join(found)

def detect_rain(text_content):
    """
    Scans selection table text content to check if rain is present.
    Returns 'Yes' if rain is annotated, 'No' otherwise.
    """
    if not text_content:
        return "No"
    if "rain" in text_content.lower():
        return "Yes"
    return "No"

def extract_avg_power_density(full_path):
    """
    Parses selection table text file and returns non-empty 'Avg Power Density' value.
    Returns 'N/A' if not found.
    """
    try:
        with open(full_path, "r", encoding="utf-8", errors="ignore") as fp:
            reader = csv.reader(fp, delimiter="\t")
            header = None
            for row in reader:
                if not row:
                    continue
                if "Selection" in row or any("avg power density" in c.lower() for c in row):
                    header = [c.strip() for c in row]
                    continue
                if header:
                    idx = -1
                    for i, h in enumerate(header):
                        if "avg power density" in h.lower():
                            idx = i
                            break
                    if idx != -1 and idx < len(row):
                        val = row[idx].strip()
                        if val:
                            return val
    except Exception:
        pass
    return "N/A"

def extract_full_annotation(full_path):
    """
    Parses selection table text file and returns the full string in the 'Annotation' column.
    Returns 'N/A' if not found.
    """
    try:
        with open(full_path, "r", encoding="utf-8", errors="ignore") as fp:
            reader = csv.reader(fp, delimiter="\t")
            header = None
            for row in reader:
                if not row:
                    continue
                if "Selection" in row or any("annotation" in c.lower() for c in row):
                    header = [c.strip() for c in row]
                    continue
                if header:
                    idx = -1
                    for i, h in enumerate(header):
                        if h.lower() == "annotation":
                            idx = i
                            break
                    if idx != -1 and idx < len(row):
                        val = row[idx].strip()
                        if val:
                            return val
    except Exception:
        pass
    return "N/A"

def load_file_times_lookup():
    """Loads fallback timestamp metadata from model_training_file_times.csv if available."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    possible_paths = [
        os.path.join(script_dir, "..", "model_training", "feature_extraction", "model_training_file_times.csv"),
        os.path.abspath("model_training/feature_extraction/model_training_file_times.csv"),
        "/Users/knottlab/Desktop/GPOCP_AC/model_training/feature_extraction/model_training_file_times.csv"
    ]
    lookup = {}
    for p in possible_paths:
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        fname = row.get("file_name")
                        if fname:
                            lookup[fname] = row
                break
            except Exception:
                pass
    return lookup

def extract_datetime_components(filename, file_times_lookup):
    """
    Extracts Year, Month, Date, Hour, Minutes from filename or lookup CSV.
    """
    match = DATETIME_PATTERN.search(filename)
    if match:
        y, m, d, hh, mm = match.groups()
        return y, m, d, hh, mm

    if filename in file_times_lookup:
        row = file_times_lookup[filename]
        ext_date = row.get("extracted_date", "")
        if ext_date and "-" in ext_date:
            parts = ext_date.split("-")
            if len(parts) == 3:
                y, m, d = parts
                h_val = row.get("extracted_hour", "")
                min_val = row.get("extracted_minute", "")
                try:
                    hh = f"{int(float(h_val)):02d}" if h_val else "00"
                    mm = f"{int(float(min_val)):02d}" if min_val else "00"
                except Exception:
                    hh, mm = "00", "00"
                return y, m, d, hh, mm

    return "N/A", "N/A", "N/A", "N/A", "N/A"

def combine_datetime(year, month, date, hour, minutes):
    """Combines timestamp components at the source data's minute precision."""
    components = (year, month, date, hour, minutes)
    if any(value == "N/A" for value in components):
        return "N/A"
    return f"{year}-{month}-{date} {hour}:{minutes}"

def extract_geography(parts):
    """Returns Study Area and Locality from a Rainforest_Data-relative path."""
    if len(parts) < 3:
        return "N/A", "N/A"

    study_area = parts[1]
    if study_area not in {"Hutan Desa", "Cabang Panti", "Rangkong"}:
        return "N/A", "N/A"

    locality = parts[2] if study_area == "Hutan Desa" and len(parts) >= 4 else "N/A"
    return study_area, locality

def find_default_rainforest_dir():
    """Finds the default Rainforest_Data directory path relative to this script or workspace."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(script_dir, "..", "model_training", "Rainforest_Data"),
        os.path.join(script_dir, "Rainforest_Data"),
        os.path.abspath("model_training/Rainforest_Data"),
        os.path.abspath("Rainforest_Data"),
        "/Users/knottlab/Desktop/GPOCP_AC/model_training/Rainforest_Data"
    ]
    for candidate in candidates:
        if os.path.exists(candidate) and os.path.isdir(candidate):
            return os.path.abspath(candidate)
    return None

def build_csv(rainforest_dir, output_csv_path):
    print(f"{COLOR_CYAN}{COLOR_BOLD}=== Rainforest Data CSV Builder ==={COLOR_RESET}")
    print(f"Target Directory : {os.path.abspath(rainforest_dir)}")
    print(f"Output CSV Path  : {os.path.abspath(output_csv_path)}\n")

    if not os.path.exists(rainforest_dir) or not os.path.isdir(rainforest_dir):
        print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} Rainforest_Data path '{rainforest_dir}' does not exist or is not a directory.")
        sys.exit(1)

    file_times_lookup = load_file_times_lookup()

    # 1. First pass: Collect all files, index stems, and scan .txt annotations
    file_records = []
    wav_stems = {}             # stem -> filename
    txt_stems = {}             # stem -> filename
    txt_primates = {}          # stem -> primate detection string
    txt_rain = {}              # stem -> rain detection string ("Yes" / "No")
    txt_power_density = {}     # stem -> Avg Power Density string
    txt_full_annotations = {}  # stem -> Full Annotation string

    all_found_files = []
    output_csv_abs = os.path.abspath(output_csv_path)
    for root, _, files in os.walk(rainforest_dir):
        if "__pycache__" in root or "/." in root:
            continue
        for f in files:
            if f == ".DS_Store" or f.startswith("."):
                continue
            if os.path.abspath(os.path.join(root, f)) == output_csv_abs:
                continue
            all_found_files.append((root, f))

    all_found_files.sort(key=lambda x: os.path.join(x[0], x[1]))
    total_files = len(all_found_files)

    if total_files == 0:
        print(f"{COLOR_YELLOW}No files found in '{rainforest_dir}'.{COLOR_RESET}")
        sys.exit(0)

    print("Indexing files and scanning .txt annotations & record timestamps...")
    for root, f in all_found_files:
        full_path = os.path.join(root, f)
        rel_path = os.path.relpath(full_path, rainforest_dir)
        relative_path = rel_path.replace(os.sep, "/")
        parts = rel_path.split(os.sep)

        station_id = parts[-2] if len(parts) >= 3 else "N/A"
        study_area, locality = extract_geography(parts)

        stem, file_type = extract_stem(f)

        if file_type == ".wav":
            wav_stems[stem] = f
        elif file_type == ".txt":
            txt_stems[stem] = f
            # Read selection table content to detect primates, rain, power density, and full annotation ONLY for .txt files
            try:
                with open(full_path, "r", encoding="utf-8", errors="ignore") as fp:
                    content = fp.read()
                    txt_primates[stem] = detect_primates(content)
                    txt_rain[stem] = detect_rain(content)
                txt_power_density[stem] = extract_avg_power_density(full_path)
                txt_full_annotations[stem] = extract_full_annotation(full_path)
            except Exception as e:
                txt_primates[stem] = "None"
                txt_rain[stem] = "No"
                txt_power_density[stem] = "N/A"
                txt_full_annotations[stem] = "N/A"

        year, month, date, hour, minutes = extract_datetime_components(f, file_times_lookup)
        date_time = combine_datetime(year, month, date, hour, minutes)

        file_records.append({
            "filename": f,
            "relative_path": relative_path,
            "filetype": file_type,
            "station_id": station_id,
            "study_area": study_area,
            "locality": locality,
            "stem": stem,
            "date_time": date_time
        })

    # 2. Second pass: Match annotations, primates, rain, power density, and write to CSV
    csv_rows = []
    wav_count = 0
    txt_count = 0
    other_count = 0
    matched_wav_count = 0
    matched_txt_count = 0

    txt_primate_stats = {}
    txt_rain_stats = {"Yes": 0, "No": 0}

    print("Building CSV records...")
    for idx, rec in enumerate(file_records, 1):
        print_progress_bar(idx, total_files)
        f_name = rec["filename"]
        relative_path = rec["relative_path"]
        f_type = rec["filetype"]
        stem = rec["stem"]
        station_id = rec["station_id"]
        study_area = rec["study_area"]
        locality = rec["locality"]
        date_time = rec["date_time"]

        if f_type == ".wav":
            wav_count += 1
            if stem in txt_stems:
                annotated_val = txt_stems[stem]
                matched_wav_count += 1
            else:
                annotated_val = "N/A (No annotation file)"
            primates_val = "N/A"
            rain_val = "N/A"
            power_density_val = "N/A"
            annotation_val = "N/A"

        elif f_type == ".txt":
            txt_count += 1
            if stem in wav_stems:
                annotated_val = wav_stems[stem]
                matched_txt_count += 1
            else:
                annotated_val = "N/A (No wav file)"
            primates_val = txt_primates.get(stem, "None")
            txt_primate_stats[primates_val] = txt_primate_stats.get(primates_val, 0) + 1
            rain_val = txt_rain.get(stem, "No")
            txt_rain_stats[rain_val] = txt_rain_stats.get(rain_val, 0) + 1
            power_density_val = txt_power_density.get(stem, "N/A")
            annotation_val = txt_full_annotations.get(stem, "N/A")

        else:
            other_count += 1
            annotated_val = "N/A"
            primates_val = "N/A"
            rain_val = "N/A"
            power_density_val = "N/A"
            annotation_val = "N/A"

        csv_rows.append({
            "file_name": f_name,
            "relative_path": relative_path,
            "file_type": f_type,
            "paired_file_name": annotated_val,
            "station_id": station_id,
            "study_area": study_area,
            "locality": locality,
            "recorded_at": date_time,
            "annotation": annotation_val,
            "primates": primates_val,
            "rain": rain_val,
            "avg_power_density_db_fs_hz": power_density_val
        })

    print("\nWriting to CSV...")
    # Ensure output directory exists
    out_dir = os.path.dirname(os.path.abspath(output_csv_path))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    headers = [
        "file_name", "relative_path", "file_type", "paired_file_name", "station_id",
        "study_area", "locality", "recorded_at",
        "annotation", "primates", "rain", "avg_power_density_db_fs_hz"
    ]
    with open(output_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=headers)
        writer.writeheader()
        writer.writerows(csv_rows)

    print(f"\n{COLOR_GREEN}{COLOR_BOLD}Success!{COLOR_RESET} CSV generated successfully.")
    print(f"Total files processed : {total_files}")
    print(f"  - .wav files        : {wav_count} (Annotated matched: {matched_wav_count})")
    print(f"  - .txt files        : {txt_count} (Audio matched: {matched_txt_count})")
    if other_count > 0:
        print(f"  - Other files       : {other_count}")
    print("\n.txt File Primate Distribution:")
    for species, count in sorted(txt_primate_stats.items(), key=lambda x: x[1], reverse=True):
        print(f"  - {species:<18} : {count}")
    print("\n.txt File Rain Annotation:")
    print(f"  - Rain Present (Yes) : {txt_rain_stats.get('Yes', 0)}")
    print(f"  - Rain Absent (No)   : {txt_rain_stats.get('No', 0)}")

    print(f"\nOutput saved to       : {os.path.abspath(output_csv_path)}")

def main():
    parser = argparse.ArgumentParser(description="Build CSV inventory and annotation matching for Rainforest_Data.")
    parser.add_argument("-i", "--input_dir", type=str, default=None,
                        help="Path to Rainforest_Data directory (default: auto-detected)")
    parser.add_argument("-o", "--output_csv", type=str, default=None,
                        help="Output CSV filepath (default: Tools_Generate_Annotate_Data/rainforest_data_files.csv)")

    args = parser.parse_args()

    rainforest_dir = args.input_dir
    if not rainforest_dir:
        rainforest_dir = find_default_rainforest_dir()
        if not rainforest_dir:
            print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} Could not automatically locate 'Rainforest_Data' directory.")
            print("Please specify path using: python3 build_rainforest_csv.py -i <path_to_Rainforest_Data>")
            sys.exit(1)

    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_csv = args.output_csv
    if not output_csv:
        output_csv = os.path.join(script_dir, "rainforest_data_files.csv")

    build_csv(rainforest_dir, output_csv)

if __name__ == "__main__":
    main()
