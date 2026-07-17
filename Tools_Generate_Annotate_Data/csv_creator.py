#!/usr/bin/env python3
"""
CSV Creator for Selection Table Annotations
Loops over all Raven selection files (.txt) in a target directory and compiles a single
aggregated CSV (.csv) file containing the file name, selection ID, view, and the 6 parsed annotation fields.
"""

import os
import sys
import csv

# ANSI Terminal Colors
COLOR_RESET = "\033[0m"
COLOR_BOLD = "\033[1m"
COLOR_GREEN = "\033[32m"
COLOR_RED = "\033[31m"
COLOR_YELLOW = "\033[33m"
COLOR_CYAN = "\033[36m"

def parse_annotation(annotation_str):
    """
    Parses a single comma-separated annotation string into its 6 sub-components.
    Pads or merges fields to ensure clean parsing.
    """
    if not annotation_str or not annotation_str.strip():
        return ["NA", "NA", "NA", "NA", "NA", "NA"]
        
    parts = [p.strip() for p in annotation_str.split(",")]
    if len(parts) < 6:
        parts += ["NA"] * (6 - len(parts))
    elif len(parts) > 6:
        parts[5] = ", ".join(parts[5:])
        parts = parts[:6]
        
    return parts

def print_progress_bar(iteration, total, length=40):
    """
    Prints a dynamic text-based progress bar to the terminal.
    """
    percent = 100 * (iteration / float(total))
    filled_length = int(length * iteration // total)
    bar = '=' * filled_length + '-' * (length - filled_length)
    sys.stdout.write(f'\rProgress: |{bar}| {percent:.1f}% ({iteration}/{total} files)')
    sys.stdout.flush()

def main():
    target_dir = "."
    output_filename = "aggregated_selections.csv"
    
    # Simple argument parsing
    if len(sys.argv) > 1:
        target_dir = sys.argv[1]
    if len(sys.argv) > 2:
        output_filename = sys.argv[2]
        
    if not os.path.exists(target_dir):
        print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} Path '{target_dir}' does not exist.")
        sys.exit(1)
        
    if not os.path.isdir(target_dir):
        # If target_dir is actually a file, use its directory
        if os.path.isfile(target_dir):
            target_dir = os.path.dirname(target_dir) or "."
        else:
            print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} Path '{target_dir}' is not a directory.")
            sys.exit(1)
            
    print(f"{COLOR_CYAN}{COLOR_BOLD}=== Selections CSV Creator ==={COLOR_RESET}")
    print(f"Scanning directory: {os.path.abspath(target_dir)}")
    
    # Find all .txt files
    txt_files = []
    for root, _, files in os.walk(target_dir):
        # Skip pycache and hidden folders
        if "__pycache__" in root or "/." in root:
            continue
        for file in files:
            if file.endswith(".txt"):
                txt_files.append(os.path.join(root, file))
                
    txt_files.sort()
    
    if not txt_files:
        print(f"{COLOR_YELLOW}No .txt files found to process.{COLOR_RESET}")
        sys.exit(0)
        
    # Read selection files and aggregate data
    all_rows = []
    processed_files_count = 0
    total_files = len(txt_files)
    
    for idx, file_path in enumerate(txt_files, 1):
        print_progress_bar(idx, total_files)
        
        # Verify it's a selection table (contains headers 'Selection' and 'Annotation')
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                first_line = f.readline()
                if not first_line or "Selection" not in first_line or "Annotation" not in first_line:
                    continue
        except Exception:
            continue
            
        filename = os.path.basename(file_path)
        processed_files_count += 1
        
        # Read the rows
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                # Use tab delimiter for selection files
                reader = csv.DictReader(f, delimiter='\t')
                
                for row in reader:
                    # Clean keys/values
                    cleaned_row = {k.strip(): (v.strip() if v else "") for k, v in row.items() if k}
                    
                    selection_id = cleaned_row.get("Selection", "")
                    view = cleaned_row.get("View", "")
                    annotation = cleaned_row.get("Annotation", "")
                    
                    # Parse the 6 annotation sub-fields
                    parsed_ann = parse_annotation(annotation)
                    
                    all_rows.append({
                        "File Name": filename,
                        "Selection": selection_id,
                        "View": view,
                        "Target": parsed_ann[0],
                        "Abiotic": parsed_ann[1],
                        "Biotic": parsed_ann[2],
                        "Species": parsed_ann[3],
                        "Noise": parsed_ann[4],
                        "Notes": parsed_ann[5]
                    })
        except Exception as e:
            sys.stdout.write("\n")
            print(f"{COLOR_YELLOW}Warning:{COLOR_RESET} Failed to read file '{filename}': {e}")
            
    # Print a final newline after progress bar completes
    print()
    
    if not all_rows:
        print(f"{COLOR_YELLOW}No selection records found in the scanned files.{COLOR_RESET}")
        sys.exit(0)
        
    print(f"Processed {processed_files_count} selection file(s). Total records found: {len(all_rows)}")
    
    # Write to CSV
    output_path = os.path.abspath(output_filename)
    headers = ["File Name", "Selection", "View", "Target", "Abiotic", "Biotic", "Species", "Noise", "Notes"]
    
    try:
        with open(output_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(all_rows)
            
        print(f"{COLOR_GREEN}{COLOR_BOLD}Success!{COLOR_RESET} Aggregated CSV saved to:")
        print(f"  {output_path}")
    except Exception as e:
        print(f"{COLOR_RED}{COLOR_BOLD}Error writing output CSV:{COLOR_RESET} {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
