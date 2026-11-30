#!/usr/bin/env python3
"""
Annotation Nullifyer Script
Scans selection table (.txt) files and replaces the second-to-last item 
in the Annotation column with "NA".
"""

import os
import sys
import argparse
import shutil

# ANSI Terminal Colors
COLOR_RESET = "\033[0m"
COLOR_BOLD = "\033[1m"
COLOR_GREEN = "\033[32m"
COLOR_RED = "\033[31m"
COLOR_YELLOW = "\033[33m"
COLOR_CYAN = "\033[36m"
COLOR_MAGENTA = "\033[35m"


def print_header():
    print(f"{COLOR_CYAN}{COLOR_BOLD}==================================================")
    print("           Annotation Nullifyer Script            ")
    print(f"=================================================={COLOR_RESET}\n")


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Replaces the second-to-last field inside the Annotation column with 'NA' in selection table text files."
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=None,
        help="Path to file or directory to scan. Defaults to prompting or current directory.",
    )
    parser.add_argument(
        "-d",
        "--dry-run",
        action="store_true",
        help="Run without making any changes to files. Show what would be changed.",
    )
    parser.add_argument(
        "-b",
        "--backup",
        action="store_true",
        help="Create a backup file (.bak) of original files before modifying them.",
    )
    return parser.parse_args()


def process_annotation(annotation_str):
    """
    Splits the annotation string by commas, replaces the second-to-last field
    with 'NA', and returns the reconstructed string.
    """
    if not annotation_str or not annotation_str.strip():
        return annotation_str

    parts = [p.strip() for p in annotation_str.split(",")]
    if len(parts) < 2:
        # Cannot replace second-to-last if there are fewer than 2 elements
        return annotation_str

    # Replace second-to-last element with 'NA'
    parts[-2] = "NA"
    return ", ".join(parts)


def process_file(file_path, dry_run, backup):
    """
    Reads a single selection table file, modifies the Annotation column's
    second-to-last field, and writes the file back.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        print(f"{COLOR_RED}Error reading file '{file_path}': {e}{COLOR_RESET}")
        return False, 0

    lines = content.splitlines(keepends=True)
    if not lines:
        return False, 0

    # Parse headers
    header_line = lines[0]
    headers = [h.strip() for h in header_line.split("\t")]
    if "Selection" not in headers or "Annotation" not in headers:
        # Not a valid selection table format we care about
        return False, 0

    annotation_idx = headers.index("Annotation")
    modified_rows_count = 0
    new_lines = []
    new_lines.append(header_line)

    for idx, line in enumerate(lines[1:], start=2):
        if not line.strip():
            new_lines.append(line)
            continue

        columns = line.split("\t")
        # Ensure we don't crash if a line has fewer columns than header or is malformed
        if len(columns) <= annotation_idx:
            new_lines.append(line)
            continue

        orig_annotation = columns[annotation_idx].strip()
        new_annotation = process_annotation(orig_annotation)

        if orig_annotation != new_annotation:
            # Reconstruct the line preserving the original ending or tab formatting
            # Note: We need to preserve the trailing newline character at the end of the line
            line_ending = ""
            raw_cols = list(columns)
            # Check if last column has the newline
            last_col_val = raw_cols[-1]
            for ending in ["\r\n", "\n"]:
                if last_col_val.endswith(ending):
                    line_ending = ending
                    # Strip the ending from the last column for processing
                    raw_cols[-1] = last_col_val[:-len(ending)]
                    break

            raw_cols[annotation_idx] = new_annotation
            new_line = "\t".join(raw_cols) + line_ending
            new_lines.append(new_line)
            modified_rows_count += 1

            # Log the change
            print(f"  {COLOR_YELLOW}Line {idx}:{COLOR_RESET}")
            print(f"    {COLOR_RED}- {orig_annotation}{COLOR_RESET}")
            print(f"    {COLOR_GREEN}+ {new_annotation}{COLOR_RESET}")
        else:
            new_lines.append(line)

    if modified_rows_count > 0:
        if dry_run:
            print(f"  {COLOR_CYAN}[DRY RUN] Would update file: {os.path.basename(file_path)} with {modified_rows_count} modification(s).{COLOR_RESET}")
        else:
            if backup:
                backup_path = file_path + ".bak"
                try:
                    shutil.copy2(file_path, backup_path)
                    print(f"  {COLOR_CYAN}Created backup: {os.path.basename(backup_path)}{COLOR_RESET}")
                except Exception as e:
                    print(f"  {COLOR_RED}Failed to create backup: {e}{COLOR_RESET}")
                    return False, 0
            
            try:
                # Reconstruct full content
                new_content = "".join(new_lines)
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(new_content)
                print(f"  {COLOR_GREEN}[SUCCESS] Updated file: {os.path.basename(file_path)} ({modified_rows_count} row(s) modified).{COLOR_RESET}")
            except Exception as e:
                print(f"  {COLOR_RED}Error writing file '{file_path}': {e}{COLOR_RESET}")
                return False, 0
        return True, modified_rows_count

    return False, 0


def main():
    print_header()
    args = parse_arguments()

    target_path = args.path
    if not target_path:
        target_path = input("Enter the folder or file path to scan [Default: current directory]: ").strip()
        if not target_path:
            target_path = "."

    is_explicit_file = os.path.isfile(target_path)

    if is_explicit_file:
        txt_files = [target_path]
        print(f"Target file: {COLOR_BOLD}{os.path.abspath(target_path)}{COLOR_RESET}")
    elif os.path.isdir(target_path):
        target_dir = os.path.abspath(target_path)
        print(f"Scanning directory: {COLOR_BOLD}{target_dir}{COLOR_RESET}")
        
        txt_files = []
        for root, _, files in os.walk(target_dir):
            # Skip pycache and hidden directories
            if "__pycache__" in root or "/." in root:
                continue
            for file in files:
                if file.endswith(".txt"):
                    txt_files.append(os.path.join(root, file))
    else:
        print(f"{COLOR_RED}Error: Path '{target_path}' is not a valid file or directory.{COLOR_RESET}")
        sys.exit(1)

    if not txt_files:
        print(f"{COLOR_YELLOW}No .txt files found to process.{COLOR_RESET}")
        sys.exit(0)

    txt_files.sort()

    scanned_count = 0
    modified_files_count = 0
    total_modified_rows = 0

    for file_path in txt_files:
        # Check if the file is a selection table
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                first_line = f.readline()
                if not first_line or "Selection" not in first_line or "Annotation" not in first_line:
                    continue
        except Exception:
            continue

        scanned_count += 1
        print("-" * 60)
        print(f"File: {COLOR_BOLD}{os.path.basename(file_path)}{COLOR_RESET}")

        modified, rows_mod = process_file(file_path, args.dry_run, args.backup)
        if modified:
            modified_files_count += 1
            total_modified_rows += rows_mod
        else:
            print("  No changes needed.")

    print("=" * 60)
    mode_str = " (Dry Run Mode)" if args.dry_run else ""
    print(f"{COLOR_CYAN}{COLOR_BOLD}Summary Report{mode_str}:{COLOR_RESET}")
    print(f"  Scanned selection files: {scanned_count}")
    print(f"  Modified files:          {modified_files_count}")
    print(f"  Modified annotation rows: {total_modified_rows}")
    print("=" * 60)


if __name__ == "__main__":
    main()
