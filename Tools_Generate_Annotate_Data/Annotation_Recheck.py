#!/usr/bin/env python3
"""
Annotation Recheck Report Aggregator
Loops over all Raven selection files (.txt) in a target directory and compiles a single
aggregated Markdown (.md) file containing clean tables ("charts") breaking down each annotation.
"""

import os
import sys
import csv
from datetime import datetime

# Valid Species Options from string_gen.py
SPECIES_OPTIONS = [
    "Hylobates albibarbis_Bornean white-bearded gibbon",
    "Presbytis rubicunda_Red leaf monkey",
    "Pongo pygmaeus wurmbii_Bornean orangutan",
    "Unknown Bird",
    "Unknown Amphibian",
    "Unknown Mammal"
]


def parse_annotation(annotation_str):
    """
    Parses a single comma-separated annotation string into its 6 sub-components.
    Pads or merges fields to ensure clean parsing.
    """
    if not annotation_str or not annotation_str.strip():
        return {
            "target": "NA",
            "abiotic": [],
            "biotic": [],
            "species": [],
            "noise": "NA",
            "notes": "NA"
        }
        
    parts = [p.strip() for p in annotation_str.split(",")]
    if len(parts) < 6:
        parts += ["NA"] * (6 - len(parts))
    elif len(parts) > 6:
        parts[5] = ", ".join(parts[5:])
        parts = parts[:6]
        
    target_field = parts[0]
    abiotic_field = parts[1]
    biotic_field = parts[2]
    species_field = parts[3]
    noise_field = parts[4]
    notes_field = parts[5]
    
    # Parse Abiotic items
    abiotic_items = []
    if abiotic_field.startswith("Abiotic_"):
        content = abiotic_field[len("Abiotic_"):]
        if content:
            abiotic_items = [o.strip() for o in content.split("_") if o.strip()]
            
    # Parse Biotic items
    biotic_items = []
    if biotic_field.startswith("Biotic_"):
        content = biotic_field[len("Biotic_"):]
        if content:
            biotic_items = [o.strip() for o in content.split("_") if o.strip()]
            
    # Parse Species list (checking substrings to handle internal underscores)
    species_items = []
    if species_field != "NA" and species_field.strip():
        for opt in SPECIES_OPTIONS:
            if opt in species_field:
                species_items.append(opt)
                
    return {
        "target": target_field,
        "abiotic": abiotic_items,
        "biotic": biotic_items,
        "species": species_items,
        "noise": noise_field,
        "notes": notes_field
    }


def format_cell_list(items, prefix="• "):
    """Formats a list of strings as an HTML-break separated vertical list for Markdown tables."""
    if not items:
        return "—"
    return "<br>".join([f"{prefix}{item}" for item in items])


def main():
    print("==================================================")
    print("        Annotation Recheck Report Aggregator      ")
    print("==================================================\n")
    
    target_path = None
    if len(sys.argv) > 1:
        target_path = sys.argv[1]
        print(f"Scanned folder path via arguments: {target_path}")
    else:
        target_path = input("Enter the folder path to scan [Default: current directory]: ").strip()
        if not target_path:
            target_path = "."
            
    if not os.path.exists(target_path):
        print(f"Error: Path '{target_path}' does not exist.")
        sys.exit(1)
        
    if not os.path.isdir(target_path):
        print(f"Error: '{target_path}' is not a directory. Please specify a folder.")
        sys.exit(1)
        
    # Walk directory to find all .txt files
    txt_files = []
    for root, _, files in os.walk(target_path):
        # Skip pycache and hidden directories
        if "__pycache__" in root or "/." in root:
            continue
        for file in files:
            if file.endswith(".txt"):
                txt_files.append(os.path.join(root, file))
                
    txt_files.sort()
    
    if not txt_files:
        print("No .txt files found in this directory.")
        sys.exit(0)
        
    # Filter for selection table text files
    valid_files = []
    for file_path in txt_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                first_line = f.readline()
                if first_line and "Selection" in first_line and "Annotation" in first_line:
                    valid_files.append(file_path)
        except:
            continue
            
    if not valid_files:
        print("No valid selection table files (with Selection and Annotation headers) were found.")
        sys.exit(0)
        
    print(f"Found {len(valid_files)} selection table file(s). Composing summary report...")
    
    report_lines = []
    report_lines.append("# Annotation Recheck Aggregated Summary Report")
    report_lines.append(f"- **Scanned Directory:** `{os.path.abspath(target_path)}`")
    report_lines.append(f"- **Generated On:** `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`")
    report_lines.append(f"- **Total Files Aggregated:** {len(valid_files)}")
    report_lines.append("")
    report_lines.append("---")
    report_lines.append("")
    
    for file_path in valid_files:
        filename = os.path.basename(file_path)
        relative_path = os.path.relpath(file_path, target_path)
        
        report_lines.append(f"## 📄 File: `{filename}`")
        report_lines.append(f"- **Relative Path:** `{relative_path}`")
        report_lines.append("")
        
        selections = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f, delimiter='\t')
                for row in reader:
                    clean_row = {k.strip(): (v.strip() if v else "") for k, v in row.items() if k}
                    selections.append(clean_row)
        except Exception as e:
            report_lines.append(f"⚠️ *Error reading file:* `{e}`\n")
            report_lines.append("---")
            continue
            
        if not selections:
            report_lines.append("⚠️ *No data rows found in selections file.*\n")
            report_lines.append("---")
            continue
            
        # Write Markdown Table Header
        headers = ["Sel", "Time Range", "Freq Range", "Target", "Abiotic Sources", "Biotic Sources", "Species List", "Noise", "Notes"]
        report_lines.append("| " + " | ".join(headers) + " |")
        report_lines.append("| :---: | :---: | :---: | :---: | :--- | :--- | :--- | :---: | :--- |")
        
        for sel in selections:
            sel_id = sel.get("Selection", "N/A")
            begin = sel.get("Begin Time (s)", "0.0")
            end = sel.get("End Time (s)", "0.0")
            low = sel.get("Low Freq (Hz)", "0.0")
            high = sel.get("High Freq (Hz)", "0.0")
            annotation = sel.get("Annotation", "")
            
            # Format numeric metrics cleanly
            try:
                time_range = f"`{float(begin):.2f}s - {float(end):.2f}s`"
            except (ValueError, TypeError):
                time_range = f"`{begin}s - {end}s`"
                
            try:
                freq_range = f"`{float(low):.0f} - {float(high):.0f} Hz`"
            except (ValueError, TypeError):
                freq_range = f"`{low} - {high} Hz`"
                
            info = parse_annotation(annotation)
            
            row = [
                f"**{sel_id}**",
                time_range,
                freq_range,
                f"🎯 **{info['target']}**" if info['target'] == "Target" else f"❌ {info['target']}",
                format_cell_list(info['abiotic']),
                format_cell_list(info['biotic']),
                format_cell_list(info['species']),
                f"`{info['noise']}`" if info['noise'] != "NA" else "—",
                info['notes'] if info['notes'] != "NA" else "—"
            ]
            
            # Escape pipe symbols in notes to avoid table breaking
            row[8] = row[8].replace("|", "\\|")
            
            report_lines.append("| " + " | ".join(row) + " |")
            
        report_lines.append("")
        report_lines.append("---")
        report_lines.append("")
        
    output_filename = "annotation_recheck_summary.md"
    output_path = os.path.abspath(output_filename)
    
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("\n".join(report_lines))
        print(f"\n[SUCCESS] Aggregated report written to:")
        print(f"  {os.path.abspath(output_path)}")
    except Exception as e:
        print(f"Error writing report output file: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
