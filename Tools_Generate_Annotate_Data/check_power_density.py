#!/usr/bin/env python3
import os
import sys

# ANSI Terminal Colors for user-friendly output
COLOR_RESET = "\033[0m"
COLOR_BOLD = "\033[1m"
COLOR_GREEN = "\033[32m"
COLOR_RED = "\033[31m"
COLOR_YELLOW = "\033[33m"
COLOR_CYAN = "\033[36m"

def check_file_power_density(file_path):
    """
    Checks if a selection file has a valid power density value in the Spectrogram rows.
    Returns: (is_valid, power_densities, reason)
      - is_valid: bool (True if power density exists and is numeric for spectrogram rows)
      - power_densities: list of floats/strings (values found in spectrogram rows)
      - reason: str (description of validation issue if invalid, or success description)
    """
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        
        if not lines:
            return False, [], "File is empty"
            
        header_line = lines[0].strip('\n')
        header = header_line.split('\t')
        
        # Check if this is a Raven selections file
        if "Selection" not in header or "Annotation" not in header:
            return False, [], "Not a Raven selections table (missing 'Selection' or 'Annotation' header)"
            
        # Check for View column
        try:
            view_idx = header.index("View")
        except ValueError:
            return False, [], "Missing 'View' column header"
            
        # Check if the power density header exists
        power_density_col = None
        for col in header:
            if "power density" in col.lower():
                power_density_col = col
                break
                
        if not power_density_col:
            return False, [], "Missing 'Avg Power Density' column header"
            
        pd_idx = header.index(power_density_col)
        
        # Read the data rows
        data_lines = lines[1:]
        spectrogram_rows = []
        power_densities = []
        
        for line_num, line in enumerate(data_lines, start=2):
            line_stripped = line.strip('\n')
            if not line_stripped:
                continue
            parts = line_stripped.split('\t')
            if len(parts) <= max(view_idx, pd_idx):
                # Malformed row or missing columns at the end
                continue
                
            view_val = parts[view_idx].strip()
            pd_val = parts[pd_idx].strip()
            
            # Check if this is a spectrogram row
            if "spectrogram" in view_val.lower():
                spectrogram_rows.append((line_num, view_val, pd_val))
                
        if not spectrogram_rows:
            return False, [], "No 'Spectrogram' rows found in file"
            
        # Validate that each spectrogram row has a numeric power density
        for line_num, view_val, pd_val in spectrogram_rows:
            if not pd_val:
                return False, [], f"Row {line_num} ('{view_val}') has empty power density"
            try:
                # Ensure it is a valid numeric value
                float(pd_val)
                power_densities.append(pd_val)
            except ValueError:
                return False, [], f"Row {line_num} ('{view_val}') has non-numeric power density: '{pd_val}'"
                
        return True, power_densities, "Valid"
        
    except Exception as e:
        return False, [], f"Error reading file: {str(e)}"

def main():
    print(f"{COLOR_CYAN}{COLOR_BOLD}=== Power Density Checker ==={COLOR_RESET}")
    
    # Get search directory path
    if len(sys.argv) > 1:
        target_dir = sys.argv[1]
    else:
        # Default to current workspace directory
        script_dir = os.path.dirname(os.path.abspath(__file__))
        default_dir = os.path.dirname(script_dir) # GPOCP_AC workspace root
        
        prompt = f"Enter directory path to search recursively [Default: {default_dir}]: "
        try:
            user_input = input(prompt).strip()
        except (KeyboardInterrupt, EOFError):
            user_input = ""
        target_dir = user_input if user_input else default_dir
        
    if not os.path.isdir(target_dir):
        if os.path.isfile(target_dir):
            target_dir = os.path.dirname(target_dir)
        else:
            print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} Path '{target_dir}' is not a directory.")
            sys.exit(1)
            
    print(f"Scanning recursively in: {os.path.abspath(target_dir)}\n")
    
    txt_files = []
    for root, _, files in os.walk(target_dir):
        # Skip common non-data folders
        if "__pycache__" in root or "/." in root or ".git" in root or ".venv" in root:
            continue
        for file in files:
            if file.endswith(".txt"):
                txt_files.append(os.path.join(root, file))
                
    if not txt_files:
        print(f"{COLOR_YELLOW}No .txt files found.{COLOR_RESET}")
        sys.exit(0)
        
    valid_files = []
    invalid_files = []
    skipped_files = []
    
    for file_path in sorted(txt_files):
        rel_path = os.path.relpath(file_path, target_dir)
        is_valid, pd_vals, reason = check_file_power_density(file_path)
        
        if not is_valid:
            if "Not a Raven selections table" in reason:
                skipped_files.append((rel_path, reason))
            else:
                invalid_files.append((rel_path, reason))
                print(f"{COLOR_RED}[NOT FOUND]{COLOR_RESET} {rel_path} -> {reason}")
        else:
            valid_files.append((rel_path, pd_vals))
            pd_str = ", ".join(pd_vals)
            print(f"{COLOR_GREEN}[FOUND]{COLOR_RESET} {rel_path} -> Power Density: {COLOR_BOLD}{pd_str}{COLOR_RESET}")
            
    print("\n" + "="*60)
    print(f"{COLOR_BOLD}Summary of Results:{COLOR_RESET}")
    print(f"  Total .txt files found: {len(txt_files)}")
    print(f"  Valid selections files with power density: {len(valid_files)}")
    print(f"  Files missing power density: {len(invalid_files)}")
    print(f"  Non-selection .txt files skipped: {len(skipped_files)}")
    print("="*60)
    
    if invalid_files:
        print(f"\n{COLOR_RED}{COLOR_BOLD}Files where power density does not exist:{COLOR_RESET}")
        for path, reason in invalid_files:
            print(f"  - {path} ({reason})")
        sys.exit(1)
    else:
        print(f"\n{COLOR_GREEN}{COLOR_BOLD}All selection files have valid power density values!{COLOR_RESET}")
        sys.exit(0)

if __name__ == "__main__":
    main()
