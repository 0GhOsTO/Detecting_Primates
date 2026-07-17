#!/usr/bin/env python3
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
COLOR_MAGENTA = "\033[35m"

# Validation Options from string_gen.py
ABIOTIC_OPTIONS = [
    "Abiotic Aircraft",
    "Abiotic Rain",
    "Abiotic Wind",
    "Abiotic Chainsaw",
    "Abiotic Construction",
    "Abiotic River",
    "Abiotic Footstep",
    "Abiotic Movement",
    "Abiotic Unknown"
]

BIOTIC_OPTIONS = [
    "Biotic Insect",
    "Biotic Bird",
    "Biotic Mammal",
    "Biotic Human",
    "Biotic Amphibian",
    "Biotic Unknown",
]

SPECIES_OPTIONS = [
    "Hylobates albibarbis_Bornean white-bearded gibbon",
    "Presbytis rubicunda_Red leaf monkey",
    "Pongo pygmaeus wurmbii_Bornean orangutan",
    "Unknown Bird",
    "Unknown Amphibian",
    "Unknown Mammal"
]

NOISE_PRESETS = ["Noisy", "Overlap", "Quiet", "NA"]

def validate_annotation(annotation):
    """
    Validates a single annotation string based on rules from string_gen.py
    and additional rules provided by the user.
    Returns:
        errors (list of str): Severe validation errors.
        warnings (list of str): Potential design/co-occurrence inconsistencies.
    """
    errors = []
    warnings = []
    
    # Split by ", "
    fields = annotation.split(", ")
    
    if len(fields) != 6:
        # Check if they used "," instead of ", "
        alt_fields = annotation.split(",")
        if len(alt_fields) == 6:
            errors.append("Incorrect separator: fields must be separated by exactly ', ' (comma followed by space)")
            fields = [f.strip() for f in alt_fields]
        else:
            errors.append(f"Expected exactly 6 fields, found {len(fields)}: '{annotation}'")
            return errors, warnings
            
    # Field 1: Target Status
    field1 = fields[0]
    if field1 not in ["Target", "Not-Target"]:
        errors.append(f"Field 1 (Target Status) must be 'Target' or 'Not-Target', found '{field1}'")
        
    # Field 2: Abiotic Sources
    field2 = fields[1]
    if field2 == "NA":
        pass
    elif field2 == "Abiotic_":
        errors.append("Field 2 cannot be standalone 'Abiotic_'; at least one abiotic source must be selected.")
    elif field2.startswith("Abiotic_"):
        abiotic_content = field2[len("Abiotic_"):]
        options = abiotic_content.split("_")
        
        last_idx = -1
        seen = set()
        for opt in options:
            if opt not in ABIOTIC_OPTIONS:
                errors.append(f"Field 2 contains invalid abiotic option '{opt}'")
            elif opt in seen:
                errors.append(f"Field 2 contains duplicate abiotic option '{opt}'")
            else:
                seen.add(opt)
                idx = ABIOTIC_OPTIONS.index(opt)
                if idx < last_idx:
                    errors.append(f"Field 2 option '{opt}' is out of order (must follow the UI declaration sequence)")
                last_idx = idx
    else:
        errors.append(f"Field 2 must start with 'Abiotic_' or be 'NA', found '{field2}'")

    # Field 3: Biotic Sources
    field3 = fields[2]
    biotic_selected = []
    if field3 == "NA":
        pass
    elif field3 == "Biotic_":
        # Allow standalone Biotic_ but raise a warning
        warnings.append("Field 3 is standalone 'Biotic_'; typically at least one biotic source is selected.")
    elif field3.startswith("Biotic_"):
        biotic_content = field3[len("Biotic_"):]
        options = biotic_content.split("_")
        
        last_idx = -1
        seen = set()
        for opt in options:
            if opt not in BIOTIC_OPTIONS:
                errors.append(f"Field 3 contains invalid biotic option '{opt}'")
            elif opt in seen:
                errors.append(f"Field 3 contains duplicate biotic option '{opt}'")
            else:
                seen.add(opt)
                biotic_selected.append(opt)
                idx = BIOTIC_OPTIONS.index(opt)
                if idx < last_idx:
                    errors.append(f"Field 3 option '{opt}' is out of order (must follow the UI declaration sequence)")
                last_idx = idx
    else:
        errors.append(f"Field 3 must start with 'Biotic_' or be 'NA', found '{field3}'")

    # Field 4: Species List
    field4 = fields[3]
    species_selected = []
    if field4 == "NA":
        pass
    else:
        # Match against SPECIES_OPTIONS
        found_options = []
        for opt in SPECIES_OPTIONS:
            if opt in field4:
                found_options.append(opt)
                species_selected.append(opt)
                
        # Reconstruct and check order
        reconstructed = "_".join(found_options)
        if reconstructed != field4:
            errors.append(f"Field 4 (Species List) contains invalid options or is out of order, found '{field4}'")
            
    # Field 5: Noise
    field5 = fields[4]
    if not field5.strip():
        errors.append("Field 5 (Noise) cannot be empty")
        
    # Field 6: Notes
    field6 = fields[5]
    if not field6.strip():
        errors.append("Field 6 (Notes) cannot be empty")
        
    # Co-occurrence Rules: Bird Constraint
    has_biotic_bird = "Biotic Bird" in biotic_selected
    has_unknown_bird = "Unknown Bird" in species_selected or "Unknown_Bird" in field4
    
    if has_biotic_bird and not has_unknown_bird:
        errors.append("Bird Constraint Error: 'Biotic Bird' is selected in Field 3, so 'Unknown Bird' must be selected in Field 4")
    elif has_unknown_bird and not has_biotic_bird:
        errors.append("Bird Constraint Error: 'Unknown Bird' is selected in Field 4, so 'Biotic Bird' must be selected in Field 3")
        
    # Co-occurrence Rules: Mammal Constraint
    has_biotic_mammal = "Biotic Mammal" in biotic_selected
    has_mammal_species = any(
        m in species_selected for m in [
            "Hylobates albibarbis_Bornean white-bearded gibbon",
            "Presbytis rubicunda_Red leaf monkey",
            "Pongo pygmaeus wurmbii_Bornean orangutan",
            "Unknown Mammal"
        ]
    )
    if has_biotic_mammal and not has_mammal_species:
        errors.append("Mammal Constraint Error: 'Biotic Mammal' is selected in Field 3, so at least one mammal species ('Hylobates albibarbis_Bornean white-bearded gibbon', 'Presbytis rubicunda_Red leaf monkey', 'Pongo pygmaeus wurmbii_Bornean orangutan', or 'Unknown Mammal') must be selected in Field 4")
    elif has_mammal_species and not has_biotic_mammal:
        errors.append("Mammal Constraint Error: A mammal species is selected in Field 4, so 'Biotic Mammal' must be selected in Field 3")

    # Co-occurrence Rules: Amphibian Constraint
    has_biotic_amphibian = "Biotic Amphibian" in biotic_selected
    has_amphibian_species = "Unknown Amphibian" in species_selected
    if has_biotic_amphibian and not has_amphibian_species:
        errors.append("Amphibian Constraint Error: 'Biotic Amphibian' is selected in Field 3, so 'Unknown Amphibian' must be selected in Field 4")
    elif has_amphibian_species and not has_biotic_amphibian:
        errors.append("Amphibian Constraint Error: 'Unknown Amphibian' is selected in Field 4, so 'Biotic Amphibian' must be selected in Field 3")
        
    return errors, warnings

def check_file(file_path):
    """
    Parses a single selection TSV file and validates it.
    Returns a dict with verification results.
    """
    results = {
        "file_name": os.path.basename(file_path),
        "file_path": file_path,
        "is_valid_tsv": True,
        "has_selection_2": False,
        "rows_count": 0,
        "errors": [],   # list of (row_idx, selection_id, err_msg)
        "warnings": [], # list of (row_idx, selection_id, warn_msg)
    }
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            # Read first line to inspect headers
            header_line = f.readline()
            if not header_line:
                results["is_valid_tsv"] = False
                results["errors"].append((0, "N/A", "File is empty"))
                return results
                
            headers = [h.strip() for h in header_line.split('\t')]
            if "Selection" not in headers or "Annotation" not in headers:
                results["is_valid_tsv"] = False
                results["errors"].append((0, "N/A", "Missing required headers 'Selection' and/or 'Annotation'"))
                return results
                
            # Parse rows
            f.seek(0)
            reader = csv.DictReader(f, delimiter='\t')
            for idx, row in enumerate(reader, start=2): # Headers are line 1, so data starts at line 2
                results["rows_count"] += 1
                sel_id = row.get("Selection", "").strip()
                annotation = row.get("Annotation", "")
                
                # Check for Selection 2
                if sel_id == "2":
                    results["has_selection_2"] = True
                
                # Check Begin Time (s)
                begin_time_str = row.get("Begin Time (s)")
                if begin_time_str is not None:
                    try:
                        begin_time = float(begin_time_str)
                        if abs(begin_time - 0.0) > 0.001:
                            results["errors"].append((idx, sel_id, f"Begin Time (s) must be 0.00, found '{begin_time_str}'"))
                    except ValueError:
                        results["errors"].append((idx, sel_id, f"Begin Time (s) is not a valid float: '{begin_time_str}'"))
                else:
                    results["errors"].append((idx, sel_id, "Missing 'Begin Time (s)' column"))

                # Check End Time (s)
                end_time_str = row.get("End Time (s)")
                if end_time_str is not None:
                    try:
                        end_time = float(end_time_str)
                        if abs(end_time - 3.0) > 0.001:
                            results["errors"].append((idx, sel_id, f"End Time (s) must be 3.00, found '{end_time_str}'"))
                    except ValueError:
                        results["errors"].append((idx, sel_id, f"End Time (s) is not a valid float: '{end_time_str}'"))
                else:
                    results["errors"].append((idx, sel_id, "Missing 'End Time (s)' column"))

                # Check Low Freq (Hz)
                low_freq_str = row.get("Low Freq (Hz)")
                if low_freq_str is not None:
                    try:
                        low_freq = float(low_freq_str)
                        if abs(low_freq - 0.0) > 0.1:
                            results["errors"].append((idx, sel_id, f"Low Freq (Hz) must be 0.00, found '{low_freq_str}'"))
                    except ValueError:
                        results["errors"].append((idx, sel_id, f"Low Freq (Hz) is not a valid float: '{low_freq_str}'"))
                else:
                    results["errors"].append((idx, sel_id, "Missing 'Low Freq (Hz)' column"))

                # Check High Freq (Hz)
                high_freq_str = row.get("High Freq (Hz)")
                if high_freq_str is not None:
                    try:
                        high_freq = float(high_freq_str)
                        if abs(high_freq - 4000.0) > 0.1:
                            results["errors"].append((idx, sel_id, f"High Freq (Hz) must be 4000.00, found '{high_freq_str}'"))
                    except ValueError:
                        results["errors"].append((idx, sel_id, f"High Freq (Hz) is not a valid float: '{high_freq_str}'"))
                else:
                    results["errors"].append((idx, sel_id, "Missing 'High Freq (Hz)' column"))
                    
                # Validate annotation
                if annotation is None:
                    annotation = ""
                else:
                    annotation = annotation.strip()
                    
                errs, warns = validate_annotation(annotation)
                for err in errs:
                    results["errors"].append((idx, sel_id, err))
                for warn in warns:
                    results["warnings"].append((idx, sel_id, warn))
                    
    except Exception as e:
        results["is_valid_tsv"] = False
        results["errors"].append((0, "N/A", f"Error reading file: {str(e)}"))
        
    return results

def main():
    # Target path defaults to current workspace directory
    path_arg = sys.argv[1] if len(sys.argv) > 1 else "."
    
    is_explicit_file = os.path.isfile(path_arg)
    
    if is_explicit_file:
        txt_files = [path_arg]
        target_dir = os.path.dirname(os.path.abspath(path_arg))
        print(f"{COLOR_CYAN}{COLOR_BOLD}=== Selection Table Validator ==={COLOR_RESET}")
        print(f"Validating file: {os.path.abspath(path_arg)}")
    elif os.path.isdir(path_arg):
        target_dir = os.path.abspath(path_arg)
        print(f"{COLOR_CYAN}{COLOR_BOLD}=== Selection Table Validator ==={COLOR_RESET}")
        print(f"Scanning directory: {target_dir}")
        
        # Scan for *.txt files
        txt_files = []
        for root, _, files in os.walk(target_dir):
            # Skip pycache and hidden dirs
            if "__pycache__" in root or "/." in root:
                continue
            for file in files:
                if file.endswith(".txt"):
                    txt_files.append(os.path.join(root, file))
    else:
        print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} Path '{path_arg}' is not a valid file or directory.")
        sys.exit(1)
        
    if not txt_files:
        print(f"{COLOR_YELLOW}No .txt files found to scan.{COLOR_RESET}")
        sys.exit(0)
        
    if not is_explicit_file:
        print(f"Found {len(txt_files)} .txt file(s). Inspecting selection formats...")
    print("-" * 60)
    
    scanned_count = 0
    selection_2_files = []
    failed_files = []
    
    for file_path in sorted(txt_files):
        # If it's a directory scan, skip files without headers to avoid false positives.
        # If it was explicitly requested as a file, report an error if it doesn't match.
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                first_line = f.readline()
                if not first_line or "Selection" not in first_line or "Annotation" not in first_line:
                    if is_explicit_file:
                        print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} The file '{file_path}' does not contain required selection table headers ('Selection' and 'Annotation').")
                        sys.exit(1)
                    continue
        except Exception as e:
            if is_explicit_file:
                print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} Could not read file '{file_path}': {e}")
                sys.exit(1)
            continue
            
        scanned_count += 1
        res = check_file(file_path)
        
        file_label = f"{COLOR_BOLD}{res['file_name']}{COLOR_RESET}"
        
        # Report Selection 2 existence
        if res["has_selection_2"]:
            sel2_status = f"{COLOR_GREEN}Selection 2 FOUND{COLOR_RESET}"
            selection_2_files.append(res["file_name"])
        else:
            sel2_status = f"{COLOR_YELLOW}Selection 2 NOT FOUND{COLOR_RESET}"
            
        # Report validation status
        if not res["is_valid_tsv"]:
            status_label = f"{COLOR_RED}[PARSE ERROR]{COLOR_RESET}"
            failed_files.append(res["file_name"])
        elif res["errors"]:
            status_label = f"{COLOR_RED}[FAILED VALIDATION]{COLOR_RESET}"
            failed_files.append(res["file_name"])
        else:
            status_label = f"{COLOR_GREEN}[PASSED]{COLOR_RESET}"
            
        print(f"File: {file_label}")
        print(f"  * Status: {status_label}")
        print(f"  * Selection 2: {sel2_status}")
        
        if res["errors"]:
            print(f"  * {COLOR_RED}Errors ({len(res['errors'])}):{COLOR_RESET}")
            for line_no, sel, err in res["errors"]:
                print(f"    - Line {line_no} (Sel {sel}): {err}")
                
        if res["warnings"]:
            print(f"  * {COLOR_YELLOW}Warnings ({len(res['warnings'])}):{COLOR_RESET}")
            for line_no, sel, warn in res["warnings"]:
                print(f"    - Line {line_no} (Sel {sel}): {warn}")
                
        print("-" * 60)
        
    print(f"\n{COLOR_CYAN}{COLOR_BOLD}=== Summary Report ==={COLOR_RESET}")
    print(f"Total selection files scanned: {scanned_count}")
    print(f"Files with Selection 2:        {len(selection_2_files)}")
    if selection_2_files:
        for f in selection_2_files:
            print(f"  - {f}")
            
    print(f"Files with validation errors:  {len(failed_files)}")
    if failed_files:
        for f in failed_files:
            print(f"  - {COLOR_RED}{f}{COLOR_RESET}")
            
    print("-" * 60)
    if failed_files:
        print(f"{COLOR_RED}{COLOR_BOLD}Validation Failed!{COLOR_RESET} Some annotations did not match the rules.")
        sys.exit(1)
    else:
        print(f"{COLOR_GREEN}{COLOR_BOLD}Validation Successful!{COLOR_RESET} All scanned files conform to rules.")
        sys.exit(0)

if __name__ == "__main__":
    main()
