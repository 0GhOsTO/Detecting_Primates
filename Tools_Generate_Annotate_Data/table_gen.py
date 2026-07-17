#!/usr/bin/env python3
import os
import sys
import csv
import re

# ANSI Terminal Colors
COLOR_RESET = "\033[0m"
COLOR_BOLD = "\033[1m"
COLOR_GREEN = "\033[32m"
COLOR_RED = "\033[31m"
COLOR_YELLOW = "\033[33m"
COLOR_CYAN = "\033[36m"

# Regex to parse the metadata from the filename
# Matches pattern: <Species>_conf<Score>_bin<Range>_<Index>_<Unit>_<Date>_<Time>_<StartOffset>s_<EndOffset>s.Table.X.selections.txt
FILENAME_PATTERN = re.compile(
    r'^(?P<species>[A-Za-z0-9]+)_'
    r'conf(?P<confidence>[0-9.]+)_'
    r'bin(?P<bin>[0-9.-]+)_'
    r'(?P<index>[0-9]+)_'
    r'(?P<unit>[A-Za-z0-9]+)_'
    r'(?P<date>[0-9]{8})_'
    r'(?P<time>[0-9]{6})_'
    r'(?P<offset_start>[0-9.]+)s_'
    r'(?P<offset_end>[0-9.]+)s'
)

def parse_filename_metadata(filename):
    """
    Parses metadata fields from the filename using regex.
    Returns a dict with metadata fields, or default values if no match.
    """
    match = FILENAME_PATTERN.search(filename)
    if match:
        d = match.groupdict()
        return {
            "Species": d["species"],
            "Confidence": d["confidence"],
            "Bin": d["bin"],
            "Index": d["index"],
            "Unit": d["unit"],
            "Date": d["date"],
            "Time": d["time"],
            "Offset Start (s)": d["offset_start"],
            "Offset End (s)": d["offset_end"],
        }
    else:
        return {
            "Species": "N/A",
            "Confidence": "N/A",
            "Bin": "N/A",
            "Index": "N/A",
            "Unit": "N/A",
            "Date": "N/A",
            "Time": "N/A",
            "Offset Start (s)": "N/A",
            "Offset End (s)": "N/A",
        }

def split_annotation(annotation):
    """
    Splits the Annotation field into 6 distinct sub-fields.
    """
    if not annotation or not annotation.strip():
        return {
            "Annotation_Target": "N/A",
            "Annotation_Abiotic": "N/A",
            "Annotation_Biotic": "N/A",
            "Annotation_Species": "N/A",
            "Annotation_Noise": "N/A",
            "Annotation_Notes": "N/A",
        }
        
    parts = [p.strip() for p in annotation.split(",")]
    if len(parts) < 6:
        parts += ["N/A"] * (6 - len(parts))
    elif len(parts) > 6:
        # If there are more than 6 fields, combine extra fields into notes
        parts[5] = ", ".join(parts[5:])
        parts = parts[:6]
        
    return {
        "Annotation_Target": parts[0],
        "Annotation_Abiotic": parts[1],
        "Annotation_Biotic": parts[2],
        "Annotation_Species": parts[3],
        "Annotation_Noise": parts[4],
        "Annotation_Notes": parts[5],
    }

def to_markdown_row(values):
    escaped_values = [str(v).replace('|', '\\|') if v is not None else "" for v in values]
    return "| " + " | ".join(escaped_values) + " |"

def main():
    # Target directory defaults to current workspace directory
    target_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    
    if not os.path.isdir(target_dir):
        # Check if the path is actually a file - table_gen processes directories of files,
        # but let's handle case where directory containing that file is selected.
        if os.path.isfile(target_dir):
            target_dir = os.path.dirname(target_dir) or "."
        else:
            print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} Path '{target_dir}' is not a directory.")
            sys.exit(1)
        
    print(f"{COLOR_CYAN}{COLOR_BOLD}=== Selections Aggregator (Table Gen) ==={COLOR_RESET}")
    print(f"Scanning directory: {os.path.abspath(target_dir)}")
    
    # Find all txt files
    txt_files = []
    for root, _, files in os.walk(target_dir):
        # Skip pycache and hidden folders
        if "__pycache__" in root or "/." in root:
            continue
        for file in files:
            if file.endswith(".txt"):
                txt_files.append(os.path.join(root, file))
                
    if not txt_files:
        print(f"{COLOR_YELLOW}No .txt files found to process.{COLOR_RESET}")
        sys.exit(0)
        
    # Read selection files and aggregate data
    all_rows = []
    tsv_headers = set()
    processed_files = []
    
    for file_path in sorted(txt_files):
        # Verify it's a selection table (contains headers 'Selection' and 'Annotation')
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                first_line = f.readline()
                if not first_line or "Selection" not in first_line or "Annotation" not in first_line:
                    continue
        except:
            continue
            
        filename = os.path.basename(file_path)
        processed_files.append(filename)
        
        # Parse filename metadata
        meta_dict = parse_filename_metadata(filename)
        
        # Read the rows
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f, delimiter='\t')
                # Keep track of any headers present in this file
                if reader.fieldnames:
                    for h in reader.fieldnames:
                        if h.strip():
                            tsv_headers.add(h.strip())
                            
                for row in reader:
                    # Clean keys/values
                    cleaned_row = {k.strip(): (v.strip() if v else "") for k, v in row.items() if k}
                    
                    # Split annotation field
                    annotation = cleaned_row.get("Annotation", "")
                    annotation_fields = split_annotation(annotation)
                    
                    # Merge dictionaries
                    full_row = {}
                    full_row["Source File"] = filename
                    full_row.update(meta_dict)
                    full_row.update(cleaned_row)
                    full_row.update(annotation_fields)
                    
                    all_rows.append(full_row)
        except Exception as e:
            print(f"{COLOR_YELLOW}Warning:{COLOR_RESET} Failed to read file '{filename}': {e}")
            
    if not all_rows:
        print(f"{COLOR_YELLOW}No selection records found in the scanned files.{COLOR_RESET}")
        sys.exit(0)
        
    print(f"Processed {len(processed_files)} selection file(s). Total records found: {len(all_rows)}")
    
    # Construct final CSV headers
    # Metadata headers
    metadata_headers = [
        "Source File",
        "Species",
        "Confidence",
        "Bin",
        "Index",
        "Unit",
        "Date",
        "Time",
        "Offset Start (s)",
        "Offset End (s)"
    ]
    
    # Original TSV headers (except Annotation, which we'll place before the split fields)
    original_headers_list = sorted(list(tsv_headers))
    
    # Standard ordering for Raven selections if they exist
    standard_tsv_order = [
        "Selection", "View", "Channel", "Begin Time (s)", "End Time (s)",
        "Low Freq (Hz)", "High Freq (Hz)", "Delta Time (s)", "Delta Freq (Hz)",
        "Avg Power Density (dB FS/Hz)"
    ]
    ordered_tsv_headers = [h for h in standard_tsv_order if h in tsv_headers]
    
    # Add any remaining non-standard headers
    other_headers = [h for h in original_headers_list if h not in ordered_tsv_headers and h != "Annotation"]
    
    # Annotation headers
    annotation_headers = [
        "Annotation",
        "Annotation_Target",
        "Annotation_Abiotic",
        "Annotation_Biotic",
        "Annotation_Species",
        "Annotation_Noise",
        "Annotation_Notes"
    ]
    
    final_headers = metadata_headers + ordered_tsv_headers + other_headers + annotation_headers
    
    # Output file path (current directory)
    output_filename = "aggregated_selections.md"
    output_path = os.path.abspath(output_filename)
    
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(f"# Aggregated Selections\n\n")
            f.write(f"Processed {len(processed_files)} selection file(s). Total records found: {len(all_rows)}.\n\n")
            
            # Write headers
            f.write(to_markdown_row(final_headers) + "\n")
            
            # Write separators
            f.write("| " + " | ".join([":---"] * len(final_headers)) + " |\n")
            
            # Write data rows
            for r in all_rows:
                row_values = [r.get(h, "N/A") for h in final_headers]
                f.write(to_markdown_row(row_values) + "\n")
                
        print(f"{COLOR_GREEN}{COLOR_BOLD}Success!{COLOR_RESET} Aggregated Markdown saved to:")
        print(f"  {output_path}")
    except Exception as e:
        print(f"{COLOR_RED}{COLOR_BOLD}Error writing output Markdown:{COLOR_RESET} {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
