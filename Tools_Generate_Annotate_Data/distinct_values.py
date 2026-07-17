#!/usr/bin/env python3
"""
Distinct Values Identifier for CSV Columns
Reads a CSV file, scans each column, tracks progress with a terminal percentage bar,
and outputs a clean list of unique values found in each column.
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

def print_progress_bar(iteration, total, length=40):
    """
    Prints a dynamic text-based progress bar to the terminal.
    """
    if total <= 0:
        return
    percent = 100 * (iteration / float(total))
    filled_length = int(length * iteration // total)
    bar = '=' * filled_length + '-' * (length - filled_length)
    sys.stdout.write(f'\rReading CSV: |{bar}| {percent:.1f}% ({iteration}/{total} rows)')
    sys.stdout.flush()

def main():
    csv_file = None
    
    # 1. Check command line argument
    if len(sys.argv) > 1:
        csv_file = sys.argv[1]
        
    # 2. Check defaults if no argument provided
    if not csv_file:
        possible_defaults = [
            "aggregated_selections.csv",
            "../aggregated_selections.csv",
            "Primate_Identifier/aggregated_selections.csv"
        ]
        for path in possible_defaults:
            if os.path.exists(path) and os.path.isfile(path):
                csv_file = path
                break
                
    if not csv_file:
        print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} No input CSV file specified, and no default 'aggregated_selections.csv' found.")
        print("Usage: python3 distinct_values.py <path_to_csv_file>")
        sys.exit(1)
        
    if not os.path.exists(csv_file) or not os.path.isfile(csv_file):
        print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} File '{csv_file}' does not exist or is not a file.")
        sys.exit(1)
        
    print(f"{COLOR_CYAN}{COLOR_BOLD}=== Distinct Values Identifier ==={COLOR_RESET}")
    print(f"Reading file: {os.path.abspath(csv_file)}")
    
    # Count total rows (excluding header) for progress bar calibration
    total_rows = 0
    try:
        with open(csv_file, 'r', encoding='utf-8') as f:
            # Simple line count to be fast
            for _ in f:
                total_rows += 1
        total_rows = max(0, total_rows - 1)  # Subtract header row
    except Exception as e:
        print(f"{COLOR_YELLOW}Warning:{COLOR_RESET} Could not determine total row count for progress bar: {e}")
        total_rows = 0
        
    unique_vals = {}
    headers = []
    
    try:
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            
            # Read header row
            try:
                headers = next(reader)
            except StopIteration:
                print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} CSV file is empty.")
                sys.exit(1)
                
            # Initialize sets for each header
            unique_vals = {col: set() for col in headers}
            
            # Read rows and populate unique values
            for idx, row in enumerate(reader, 1):
                if total_rows > 0:
                    print_progress_bar(idx, total_rows)
                    
                # Handle cases where row length doesn't match headers length
                for col_idx, col_name in enumerate(headers):
                    if col_idx < len(row):
                        val = row[col_idx].strip()
                        unique_vals[col_name].add(val if val else "NA")
                    else:
                        unique_vals[col_name].add("NA")
                        
        if total_rows > 0:
            print()  # Final newline after progress bar completes
            
    except Exception as e:
        if total_rows > 0:
            print()
        print(f"{COLOR_RED}{COLOR_BOLD}Error reading CSV file:{COLOR_RESET} {e}")
        sys.exit(1)
        
    print(f"\n{COLOR_GREEN}{COLOR_BOLD}--- Scan Results ---{COLOR_RESET}")
    print(f"Columns found: {len(headers)}")
    print(f"Total data rows processed: {total_rows}")
    print("-" * 50)
    
    for col in headers:
        vals = sorted(list(unique_vals[col]))
        count = len(vals)
        print(f"\n{COLOR_BOLD}Column: {col}{COLOR_RESET} ({COLOR_CYAN}{count}{COLOR_RESET} unique value(s))")
        
        # If there are too many unique values, show a sample to avoid terminal spam
        max_display = 30
        if count <= max_display:
            for v in vals:
                print(f"  - {v}")
        else:
            # Show first 15 and last 15
            for v in vals[:15]:
                print(f"  - {v}")
            print(f"  {COLOR_YELLOW}... [{count - 30} more unique values omitted] ...{COLOR_RESET}")
            for v in vals[-15:]:
                print(f"  - {v}")
                
    print(f"\n{COLOR_GREEN}{COLOR_BOLD}Analysis complete!{COLOR_RESET}\n")

    # --- Export to CSV Format 1: Summary Table ---
    summary_csv = "distinct_values_summary.csv"
    summary_path = os.path.abspath(summary_csv)
    try:
        with open(summary_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["Column Name", "Distinct Count", "Distinct Values"])
            for col in headers:
                vals = sorted(list(unique_vals[col]))
                writer.writerow([col, len(vals), "; ".join(vals)])
        print(f"{COLOR_GREEN}{COLOR_BOLD}Success!{COLOR_RESET} Saved summary table to:")
        print(f"  {summary_path}")
    except Exception as e:
        print(f"{COLOR_RED}{COLOR_BOLD}Error writing summary CSV:{COLOR_RESET} {e}")

    # --- Export to CSV Format 2: Column-aligned Sheets ---
    by_column_csv = "distinct_values_by_column.csv"
    by_column_path = os.path.abspath(by_column_csv)
    try:
        # Determine max rows needed
        max_rows = 0
        column_lists = {}
        for col in headers:
            vals = sorted(list(unique_vals[col]))
            column_lists[col] = vals
            if len(vals) > max_rows:
                max_rows = len(vals)
                
        with open(by_column_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            # Row 1: Headers
            writer.writerow(headers)
            # Row 2: Counts
            writer.writerow([f"{len(column_lists[col])} distinct values" for col in headers])
            # Row 3 onwards: Values
            for r_idx in range(max_rows):
                row_data = []
                for col in headers:
                    vals_list = column_lists[col]
                    if r_idx < len(vals_list):
                        row_data.append(vals_list[r_idx])
                    else:
                        row_data.append("")
                writer.writerow(row_data)
        print(f"{COLOR_GREEN}{COLOR_BOLD}Success!{COLOR_RESET} Saved column-aligned CSV to:")
        print(f"  {by_column_path}\n")
    except Exception as e:
        print(f"{COLOR_RED}{COLOR_BOLD}Error writing column-aligned CSV:{COLOR_RESET} {e}")

if __name__ == "__main__":
    main()
