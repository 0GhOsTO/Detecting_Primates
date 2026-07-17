#!/usr/bin/env python3
import os
import sys
import csv

# ANSI Terminal Colors
COLOR_RESET = "\033[0m"
COLOR_BOLD = "\033[1m"
COLOR_GREEN = "\033[32m"
COLOR_YELLOW = "\033[33m"
COLOR_RED = "\033[31m"
COLOR_CYAN = "\033[36m"

def find_rain_files(target_dir):
    """
    Scans the target directory for .txt files and checks if they contain
    any selection marked with "Abiotic Rain" or "Abiotic_Rain".
    """
    target_dir = os.path.abspath(target_dir)
    if not os.path.isdir(target_dir):
        print(f"{COLOR_RED}Error:{COLOR_RESET} '{target_dir}' is not a valid directory.")
        return None

    print(f"{COLOR_CYAN}{COLOR_BOLD}=== Rain Sound Selection Scanner ==={COLOR_RESET}")
    print(f"Scanning directory: {target_dir}\n")

    rain_files_data = []

    # Walk directory to find .txt files
    for root, _, files in os.walk(target_dir):
        # Skip __pycache__ and hidden folders
        if "__pycache__" in root or "/." in root:
            continue
        for file in sorted(files):
            if file.endswith(".txt"):
                file_path = os.path.join(root, file)
                matches = check_file_for_rain(file_path)
                if matches:
                    rain_files_data.append({
                        "file_name": file,
                        "file_path": file_path,
                        "matches": matches
                    })

    return rain_files_data

def check_file_for_rain(file_path):
    """
    Checks a single selection file for any row containing 'Abiotic Rain' or 'Abiotic_Rain'
    in the Annotation column or anywhere in the line.
    Returns a list of matching info (row index, selection ID, annotation).
    """
    matches = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            # Read first line to inspect headers
            header_line = f.readline()
            if not header_line:
                return matches
            
            headers = [h.strip() for h in header_line.split('\t')]
            
            # Check if it has standard selection table headers
            if "Selection" in headers and "Annotation" in headers:
                f.seek(0)
                reader = csv.DictReader(f, delimiter='\t')
                for idx, row in enumerate(reader, start=2):
                    annotation = row.get("Annotation", "")
                    # Check for variations of Abiotic Rain
                    if annotation and ("abiotic rain" in annotation.lower() or "abiotic_rain" in annotation.lower()):
                        sel_id = row.get("Selection", f"Row {idx}").strip()
                        matches.append({
                            "line": idx,
                            "selection": sel_id,
                            "annotation": annotation.strip()
                        })
            else:
                # Fallback: simple text scanning if headers are not standard
                f.seek(0)
                for idx, line in enumerate(f, start=1):
                    if "abiotic rain" in line.lower() or "abiotic_rain" in line.lower():
                        matches.append({
                            "line": idx,
                            "selection": "N/A (Non-standard table)",
                            "annotation": line.strip()
                        })
    except Exception as e:
        # Ignore files that cannot be read/parsed
        pass
        
    return matches

def main():
    # Target path defaults to the current directory if not provided
    path_arg = sys.argv[1] if len(sys.argv) > 1 else "."
    
    rain_files = find_rain_files(path_arg)
    if rain_files is None:
        sys.exit(1)
        
    if not rain_files:
        print(f"{COLOR_YELLOW}No files marked with 'Abiotic Rain' were found in this path.{COLOR_RESET}")
        sys.exit(0)
        
    print(f"{COLOR_GREEN}{COLOR_BOLD}Found {len(rain_files)} file(s) marked with rain sound:{COLOR_RESET}\n")
    
    # 1. Output the clean list of matching files (as requested: "output those file in a list")
    print(f"{COLOR_BOLD}--- File List ---{COLOR_RESET}")
    for item in rain_files:
        print(f" - {item['file_name']}")
    
    print("\n" + "-" * 60 + "\n")
    
    # 2. Output detailed info for double checking
    print(f"{COLOR_BOLD}--- Detailed Annotations ---{COLOR_RESET}")
    for item in rain_files:
        print(f"{COLOR_CYAN}{item['file_name']}{COLOR_RESET}:")
        for match in item['matches']:
            print(f"  * Selection {match['selection']} (Line {match['line']}):")
            print(f"    {COLOR_YELLOW}{match['annotation']}{COLOR_RESET}")
        print()

if __name__ == "__main__":
    main()
