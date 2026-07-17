#!/usr/bin/env python3
import os
import re
import shutil
import csv
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import tkinter.scrolledtext as scrolledtext
from datetime import datetime

class KeywordFileMoverApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Keyword File Mover")
        self.root.geometry("850x750")
        self.root.configure(bg="#f5f5f7")

        # Application state
        self.source_dir = tk.StringVar()
        self.dest_dir = tk.StringVar()
        self.keywords_str = tk.StringVar()
        self.match_mode = tk.StringVar(value="OR")       # OR / AND
        self.search_scope = tk.StringVar(value="entire")  # entire / annotation
        self.case_sensitive = tk.BooleanVar(value=False)
        
        self.scanned_files = {}  # maps filename -> dict of metadata

        # Custom Styling
        style = ttk.Style()
        style.theme_use("clam")

        # Base colors
        self.bg_main = "#f5f5f7"       # Light grey background
        self.bg_card = "#ffffff"       # White card background
        self.fg_dark = "#1d1d1f"       # Dark text
        self.fg_muted = "#86868b"      # Muted text
        self.accent_blue = "#007aff"   # Premium macOS blue
        self.accent_green = "#34c759"  # Premium macOS green
        self.border_color = "#e5e5ea"  # Subtle borders

        # Configure styles
        style.configure(".", background=self.bg_main, foreground=self.fg_dark)
        style.configure("TFrame", background=self.bg_main)
        style.configure("Card.TFrame", background=self.bg_card)
        
        # Label frame styles
        style.configure("Card.TLabelframe", background=self.bg_card, borderwidth=1, relief="solid", bordercolor=self.border_color, lightcolor=self.border_color, darkcolor=self.border_color)
        style.configure("Card.TLabelframe.Label", background=self.bg_card, font=("Helvetica Neue", 11, "bold"), foreground=self.fg_dark)
        
        # Label styles
        style.configure("TLabel", background=self.bg_main, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        style.configure("Card.TLabel", background=self.bg_card, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        style.configure("Header.TLabel", background=self.bg_main, font=("Helvetica Neue", 20, "bold"), foreground=self.fg_dark)
        style.configure("Subtitle.TLabel", background=self.bg_main, font=("Helvetica Neue", 11), foreground=self.fg_muted)
        
        # Checkbutton / Radiobutton styles
        style.configure("TCheckbutton", background=self.bg_card, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        style.configure("TRadiobutton", background=self.bg_card, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        
        # Entry style
        style.configure("TEntry", fieldbackground=self.bg_card, foreground=self.fg_dark, font=("Helvetica Neue", 10))

        # Determine macOS hand cursor name vs other OS hand cursor name
        self.cursor_type = "pointinghand" if self.root.tk.call("tk", "windowingsystem") == "aqua" else "hand2"

        # Build UI Elements
        self.create_layout()
        self.log_message("Application initialized. Please select folders to begin.")

        # Force drawing update on macOS to prevent blank white screens
        self.root.update_idletasks()
        self.root.after(100, self.force_redraw)

    def force_redraw(self):
        try:
            w = self.root.winfo_width()
            h = self.root.winfo_height()
            self.root.geometry(f"{w+1}x{h}")
            self.root.update_idletasks()
            self.root.geometry(f"{w}x{h}")
        except Exception:
            pass

    def create_layout(self):
        # Create a vertical PanedWindow to make the log height adjustable
        paned_window = ttk.Panedwindow(self.root, orient=tk.VERTICAL)
        paned_window.pack(fill=tk.BOTH, expand=True, padx=20, pady=(10, 20))

        # 1. Top pane: Main Scrollable Canvas Container
        container = ttk.Frame(paned_window)
        paned_window.add(container, weight=4)

        canvas = tk.Canvas(container, bg=self.bg_main, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        main_frame = ttk.Frame(canvas, padding=20)
        canvas_window = canvas.create_window((0, 0), window=main_frame, anchor="nw")

        def on_frame_configure(_event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def on_canvas_configure(event):
            canvas.itemconfig(canvas_window, width=event.width)

        def on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        main_frame.bind("<Configure>", on_frame_configure)
        canvas.bind("<Configure>", on_canvas_configure)
        canvas.bind_all("<MouseWheel>", on_mousewheel)

        # 3. Header Section (inside main_frame)
        header_frame = ttk.Frame(main_frame, style="TFrame")
        header_frame.pack(fill=tk.X, pady=(0, 10))

        title_label = ttk.Label(header_frame, text="Selection Table Keyword Mover", style="Header.TLabel")
        title_label.pack(anchor=tk.W)

        subtitle_label = ttk.Label(header_frame, text="Scan selection tables (.txt) for keywords and organize them into folders.", style="Subtitle.TLabel")
        subtitle_label.pack(anchor=tk.W, pady=(2, 5))

        # 4. Paths Card Frame (Source & Destination)
        paths_frame = ttk.LabelFrame(main_frame, text=" Directory Settings ", padding=15, style="Card.TLabelframe")
        paths_frame.pack(fill=tk.X, pady=10)

        # Source Row
        source_lbl = ttk.Label(paths_frame, text="Source Folder:", style="Card.TLabel")
        source_lbl.grid(row=0, column=0, sticky=tk.W, pady=5)
        
        source_entry = ttk.Entry(paths_frame, textvariable=self.source_dir, width=60)
        source_entry.grid(row=0, column=1, padx=(10, 10), pady=5, sticky="ew")
        
        source_btn = self.create_button(paths_frame, "Browse...", "#e5e5ea", self.fg_dark, self.browse_source)
        source_btn.grid(row=0, column=2, pady=5)

        # Destination Row
        dest_lbl = ttk.Label(paths_frame, text="Destination:", style="Card.TLabel")
        dest_lbl.grid(row=1, column=0, sticky=tk.W, pady=5)
        
        dest_entry = ttk.Entry(paths_frame, textvariable=self.dest_dir, width=60)
        dest_entry.grid(row=1, column=1, padx=(10, 10), pady=5, sticky="ew")
        
        dest_btn = self.create_button(paths_frame, "Browse...", "#e5e5ea", self.fg_dark, self.browse_dest)
        dest_btn.grid(row=1, column=2, pady=5)

        paths_frame.columnconfigure(1, weight=1)

        # 5. Filter Settings Card Frame
        filter_frame = ttk.LabelFrame(main_frame, text=" Filter Settings ", padding=15, style="Card.TLabelframe")
        filter_frame.pack(fill=tk.X, pady=10)

        # Keywords Row
        keywords_lbl = ttk.Label(filter_frame, text="Keywords (comma-separated):", style="Card.TLabel")
        keywords_lbl.grid(row=0, column=0, sticky=tk.W, pady=5)
        
        keywords_entry = ttk.Entry(filter_frame, textvariable=self.keywords_str, width=60)
        keywords_entry.grid(row=0, column=1, columnspan=2, padx=(10, 0), pady=5, sticky="ew")
        self.keywords_str.set("Target, Hylobates albibarbis")

        # Match Mode Row
        mode_lbl = ttk.Label(filter_frame, text="Match Mode:", style="Card.TLabel")
        mode_lbl.grid(row=1, column=0, sticky=tk.W, pady=8)

        mode_options_frame = ttk.Frame(filter_frame, style="Card.TFrame")
        mode_options_frame.grid(row=1, column=1, columnspan=2, padx=(10, 0), pady=8, sticky=tk.W)

        or_radio = ttk.Radiobutton(mode_options_frame, text="Match Any Keyword (OR)", variable=self.match_mode, value="OR", style="TRadiobutton")
        or_radio.pack(side=tk.LEFT, padx=(0, 20))
        
        and_radio = ttk.Radiobutton(mode_options_frame, text="Match All Keywords (AND)", variable=self.match_mode, value="AND", style="TRadiobutton")
        and_radio.pack(side=tk.LEFT)

        # Search Scope Row
        scope_lbl = ttk.Label(filter_frame, text="Search Scope:", style="Card.TLabel")
        scope_lbl.grid(row=2, column=0, sticky=tk.W, pady=8)

        scope_options_frame = ttk.Frame(filter_frame, style="Card.TFrame")
        scope_options_frame.grid(row=2, column=1, columnspan=2, padx=(10, 0), pady=8, sticky=tk.W)

        entire_radio = ttk.Radiobutton(scope_options_frame, text="Entire File Content", variable=self.search_scope, value="entire", style="TRadiobutton")
        entire_radio.pack(side=tk.LEFT, padx=(0, 20))
        
        ann_radio = ttk.Radiobutton(scope_options_frame, text="Only 'Annotation' Column", variable=self.search_scope, value="annotation", style="TRadiobutton")
        ann_radio.pack(side=tk.LEFT)

        # Options Row
        opts_lbl = ttk.Label(filter_frame, text="Options:", style="Card.TLabel")
        opts_lbl.grid(row=3, column=0, sticky=tk.W, pady=5)

        case_chk = ttk.Checkbutton(filter_frame, text="Case Sensitive Search", variable=self.case_sensitive, style="TCheckbutton")
        case_chk.grid(row=3, column=1, columnspan=2, padx=(10, 0), pady=5, sticky=tk.W)

        filter_frame.columnconfigure(1, weight=1)

        # 6. Results Card Frame (Table Preview & Actions)
        results_frame = ttk.LabelFrame(main_frame, text=" Matching Files Preview ", padding=15, style="Card.TLabelframe")
        results_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # Treeview setup
        cols = ("Filename", "Size", "Matched Keywords", "Status")
        self.tree = ttk.Treeview(results_frame, columns=cols, show="headings", height=8)
        self.tree.grid(row=0, column=0, columnspan=2, sticky="nsew")

        self.tree.heading("Filename", text="File Name")
        self.tree.heading("Size", text="Size (KB)")
        self.tree.heading("Matched Keywords", text="Matched Keywords")
        self.tree.heading("Status", text="Status")

        self.tree.column("Filename", width=250, anchor=tk.W)
        self.tree.column("Size", width=80, anchor=tk.E)
        self.tree.column("Matched Keywords", width=250, anchor=tk.W)
        self.tree.column("Status", width=120, anchor=tk.CENTER)

        # Treeview Scrollbar
        scrollbar_tree = ttk.Scrollbar(results_frame, orient="vertical", command=self.tree.yview)
        scrollbar_tree.grid(row=0, column=2, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar_tree.set)

        # Treeview Row Tags for colors
        self.tree.tag_configure("matched", foreground=self.fg_dark)
        self.tree.tag_configure("moved", foreground=self.accent_green)
        self.tree.tag_configure("error", foreground="red")

        # Bottom of Results Card (Summary and Action Buttons)
        self.summary_lbl = ttk.Label(results_frame, text="No scan performed yet. Select directories to start.", font=("Helvetica Neue", 10, "italic"), style="Card.TLabel")
        self.summary_lbl.grid(row=1, column=0, pady=(12, 0), sticky=tk.W)

        buttons_frame = ttk.Frame(results_frame, style="Card.TFrame")
        buttons_frame.grid(row=1, column=1, columnspan=2, pady=(12, 0), sticky=tk.E)

        self.analyze_btn = self.create_button(buttons_frame, "📊 Count & Group Files", "#e5e5ea", self.fg_dark, self.analyze_source_folder)
        self.analyze_btn.pack(side=tk.LEFT, padx=5)

        self.verify_btn = self.create_button(buttons_frame, "📂 Verify Placements", "#e5e5ea", self.fg_dark, self.verify_placements)
        self.verify_btn.pack(side=tk.LEFT, padx=5)

        self.scan_btn = self.create_button(buttons_frame, "🔍 Scan & Preview", "#e5e5ea", self.fg_dark, self.scan_files)
        self.scan_btn.pack(side=tk.LEFT, padx=5)

        self.move_btn = self.create_button(buttons_frame, "✈️ Move Matched Files", self.accent_blue, "white", self.move_files)
        self.move_btn.pack(side=tk.LEFT, padx=5)

        # 2. Bottom pane: Execution Log (adjustable height)
        log_frame = ttk.LabelFrame(paned_window, text=" Execution Log ", padding=10, style="Card.TLabelframe")
        paned_window.add(log_frame, weight=1)

        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            font=("Courier New", 9),
            bg="white",
            fg=self.fg_dark,
            height=10,  # Increased default height to 10 lines
            relief="flat",
            borderwidth=1,
            highlightbackground=self.border_color,
            highlightcolor=self.accent_blue,
            highlightthickness=1,
            padx=5,
            pady=5,
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.configure(state=tk.DISABLED)

    # UI Helpers
    def create_button(self, parent, text, bg, fg, command, padding_x=12, padding_y=6):
        btn = tk.Label(
            parent,
            text=text,
            font=("Helvetica Neue", 9, "bold"),
            bg=bg,
            fg=fg,
            padx=padding_x,
            pady=padding_y,
            cursor=self.cursor_type,
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
        )
        # Bind hover states
        hover_bg = self.get_hover_color(bg)
        btn.bind("<Enter>", lambda e: btn.configure(bg=hover_bg))
        btn.bind("<Leave>", lambda e: btn.configure(bg=bg))
        btn.bind("<Button-1>", lambda e: command())
        return btn

    def get_hover_color(self, hex_color):
        # Explicit hover colors for our palette
        if hex_color == "#e5e5ea":
            return "#d1d1d6"  # Darker gray
        elif hex_color == self.accent_blue:
            return "#0056b3"  # Darker blue
        elif hex_color == self.accent_green:
            return "#248a3d"  # Darker green
        return hex_color

    def log_message(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def browse_source(self):
        dir_path = filedialog.askdirectory(title="Select Source Folder (Contains Selection Tables)")
        if dir_path:
            self.source_dir.set(dir_path)
            self.log_message(f"Source folder selected: {dir_path}")

    def browse_dest(self):
        dir_path = filedialog.askdirectory(title="Select Destination Folder")
        if dir_path:
            self.dest_dir.set(dir_path)
            self.log_message(f"Destination folder selected: {dir_path}")

    # Core Operations Backend
    def check_keywords_in_text(self, text, keywords, match_mode, case_sensitive):
        if not keywords:
            return False, []

        matched = []
        if not case_sensitive:
            text_lower = text.lower()
            for kw in keywords:
                if kw.lower() in text_lower:
                    matched.append(kw)
        else:
            for kw in keywords:
                if kw in text:
                    matched.append(kw)

        if match_mode == "AND":
            is_match = len(matched) == len(keywords)
        else:  # OR
            is_match = len(matched) > 0

        return is_match, matched

    def check_file_match(self, file_path, keywords, match_mode, search_scope, case_sensitive):
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                if search_scope == "entire":
                    content = f.read()
                    is_match, matched = self.check_keywords_in_text(content, keywords, match_mode, case_sensitive)
                    return is_match, matched, None
                else:
                    # TSV annotation parser
                    reader = csv.reader(f, delimiter="\t")
                    try:
                        header = next(reader)
                    except StopIteration:
                        return False, [], "Empty file"

                    # Find annotation column index
                    ann_col_idx = -1
                    for idx, col in enumerate(header):
                        if col.strip().lower() == "annotation":
                            ann_col_idx = idx
                            break

                    if ann_col_idx == -1:
                        # Fallback to the last column if "Annotation" label is not found
                        if header:
                            ann_col_idx = len(header) - 1
                        else:
                            return False, [], "No columns present"

                    annotation_texts = []
                    for row in reader:
                        if len(row) > ann_col_idx:
                            annotation_texts.append(row[ann_col_idx])

                    combined_annotations = "\n".join(annotation_texts)
                    is_match, matched = self.check_keywords_in_text(combined_annotations, keywords, match_mode, case_sensitive)
                    return is_match, matched, None
        except Exception as e:
            return False, [], str(e)

    def _scan_and_group_source(self, source):
        txt_files = []
        wav_files = []
        groups = {}  # base_key -> {'txt': [], 'wav': []}
        other_files = []

        # Regex to match the time signature at the end (e.g., _1610.0s_1613.0s)
        time_pattern = re.compile(r'_\d+(?:\.\d+)?s_\d+(?:\.\d+)?s$')

        for root_dir, dirs, files in os.walk(source):
            for file in files:
                lower_name = file.lower()
                full_path = os.path.join(root_dir, file)
                if lower_name.endswith(".txt"):
                    txt_files.append(full_path)
                    # Extract base key
                    base = file[:-4]
                    for keyword in [".table.", ".selections"]:
                        if keyword in base.lower():
                            idx = base.lower().find(keyword)
                            base = base[:idx]
                            break
                    if base not in groups:
                        groups[base] = {'txt': [], 'wav': []}
                    groups[base]['txt'].append(full_path)
                elif lower_name.endswith(".wav"):
                    wav_files.append(full_path)
                    base = file[:-4]
                    if base not in groups:
                        groups[base] = {'txt': [], 'wav': []}
                    groups[base]['wav'].append(full_path)
                elif time_pattern.search(file) and not any(kw in lower_name for kw in [".table", ".selections"]):
                    # Extensionless audio file matching pattern
                    wav_files.append(full_path)
                    base = file  # the whole name is the base key
                    if base not in groups:
                        groups[base] = {'txt': [], 'wav': []}
                    groups[base]['wav'].append(full_path)
                else:
                    other_files.append(full_path)
                    
        return txt_files, wav_files, groups, other_files

    def analyze_source_folder(self):
        source = self.source_dir.get().strip()
        if not source:
            messagebox.showerror("Error", "Please select a source folder first.")
            return
        if not os.path.isdir(source):
            messagebox.showerror("Error", f"Source path is not a valid directory:\n{source}")
            return

        self.log_message("Starting source folder analysis...")

        try:
            txt_files, wav_files, groups, other_files = self._scan_and_group_source(source)

            # Calculate statistics
            total_txt = len(txt_files)
            total_wav = len(wav_files)
            total_groups = len(groups)
            
            complete_groups = 0
            txt_only_groups = 0
            wav_only_groups = 0
            
            for base, contents in groups.items():
                has_txt = len(contents['txt']) > 0
                has_wav = len(contents['wav']) > 0
                if has_txt and has_wav:
                    complete_groups += 1
                elif has_txt:
                    txt_only_groups += 1
                elif has_wav:
                    wav_only_groups += 1

            # Identify groups with multiple files of the same type (e.g., duplicate tables or recordings)
            multi_txt_groups = {k: v['txt'] for k, v in groups.items() if len(v['txt']) > 1}
            multi_wav_groups = {k: v['wav'] for k, v in groups.items() if len(v['wav']) > 1}

            # Build report message
            report_lines = [
                "Source Folder Analysis Summary",
                "-----------------------------------",
                f"Source Directory: {source}",
                "",
                f"📁 Total .txt files: {total_txt}",
                f"🎵 Total .wav files: {total_wav}",
                "",
                f"👥 Total Groups (Unique Base Names): {total_groups}",
                f"   ✅ Complete Groups (both .txt and .wav): {complete_groups}",
                f"   📝 Groups with only .txt files: {txt_only_groups}",
                f"   🔊 Groups with only .wav files: {wav_only_groups}"
            ]
            
            if len(multi_txt_groups) > 0:
                total_extra_txt = sum(len(v) for v in multi_txt_groups.values())
                report_lines.append(f"   ℹ️ Groups with multiple .txt files: {len(multi_txt_groups)} (containing {total_extra_txt} files)")
            if len(multi_wav_groups) > 0:
                total_extra_wav = sum(len(v) for v in multi_wav_groups.values())
                report_lines.append(f"   ℹ️ Groups with multiple .wav files: {len(multi_wav_groups)} (containing {total_extra_wav} files)")

            if txt_only_groups > 0:
                report_lines.append(f"\n⚠️ Note: {txt_only_groups} .txt file(s) had no matching .wav audio. They are listed in the Execution Log.")

            report_text = "\n".join(report_lines)
            
            # Log the detailed breakdown
            self.log_message("Source Folder Analysis Completed:")
            for line in report_lines:
                self.log_message(f"  {line}")
                
            # Log unmatched .txt files
            incomplete_txt = [k for k, v in groups.items() if len(v['txt']) > 0 and len(v['wav']) == 0]
            incomplete_wav = [k for k, v in groups.items() if len(v['wav']) > 0 and len(v['txt']) == 0]
            
            if incomplete_txt:
                self.log_message("The following .txt selection tables do not have a matching .wav file:")
                for base in incomplete_txt:
                    for file in groups[base]['txt']:
                        self.log_message(f"  ❌ Unmatched: '{os.path.basename(file)}'")
                    
            if incomplete_wav:
                self.log_message("Sample groups missing .txt files:")
                for item in incomplete_wav[:10]:
                    self.log_message(f"  - {item}")
                if len(incomplete_wav) > 10:
                    self.log_message(f"  - ... and {len(incomplete_wav) - 10} more")

            # Log duplicate/multiple txt files per group
            if multi_txt_groups:
                self.log_message("The following groups contain multiple .txt files (different tables for the same audio segment):")
                for base, files in multi_txt_groups.items():
                    self.log_message(f"  📂 Group '{base}' contains {len(files)} .txt files:")
                    for file in files:
                        self.log_message(f"    - {os.path.basename(file)}")

            # Show information dialog
            messagebox.showinfo("Source Folder Analysis", report_text)

        except Exception as e:
            self.log_message(f"Error during analysis: {e}")
            messagebox.showerror("Error", f"Failed to analyze source directory:\n{e}")

    def detect_species(self, annotation_text):
        if not annotation_text:
            return set()
        
        val_lower = annotation_text.lower()
        detected = set()
        
        if "pongo" in val_lower or "orangutan" in val_lower:
            detected.add("ORR")
        if "red leaf" in val_lower or "presbytis" in val_lower or "redleaf" in val_lower:
            detected.add("RLM")
        if "gibbon" in val_lower or "hylobates" in val_lower:
            detected.add("GIBB")
            
        return detected

    def check_file_species(self, file_path):
        detected_species = set()
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                reader = csv.DictReader(f, delimiter="\t")
                if not reader.fieldnames or "Annotation" not in reader.fieldnames:
                    # Fallback: scan raw file
                    f.seek(0)
                    content = f.read()
                    return self.detect_species(content)
                
                for row in reader:
                    ann = row.get("Annotation", "")
                    detected_species.update(self.detect_species(ann))
        except Exception:
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                    return self.detect_species(content)
            except Exception:
                pass
        return detected_species

    def get_correct_path(self, old_path, species):
        # species is a string like 'ORR', 'RLM', or 'GIBB'
        dir_path, filename = os.path.split(old_path)
        
        # We search for 'negative' case-insensitively in the path
        dir_lower = dir_path.replace("\\", "/").lower()
        
        # 1. Check for species-specific negative folders like 'gibb/negative' or 'orr/negative'
        sp_neg = f"/{species.lower()}/negative"
        if sp_neg in dir_lower:
            idx = dir_lower.rfind(sp_neg)
            prefix = dir_path[:idx]
            suffix = dir_path[idx + len(sp_neg):]
            new_dir = prefix + f"/{species}/Positive" + suffix
            return os.path.join(new_dir, filename)
            
        # 2. Check for general 'negative' folder
        if "/negative" in dir_lower:
            idx = dir_lower.rfind("/negative")
            prefix = dir_path[:idx]
            suffix = dir_path[idx + len("/negative"):]
            
            # If the prefix ends with species (e.g. ".../GIBB"), we just append "/Positive"
            prefix_lower = prefix.lower().replace("\\", "/")
            if prefix_lower.endswith(f"/{species.lower()}"):
                new_dir = prefix + "/Positive" + suffix
            else:
                new_dir = prefix + f"/{species}/Positive" + suffix
            return os.path.join(new_dir, filename)
            
        # 3. Fallback: split parts and replace "negative"
        parts = dir_path.replace("\\", "/").split("/")
        found_neg = False
        for i, part in enumerate(parts):
            if part.lower() == "negative":
                if i > 0 and parts[i-1].lower() == species.lower():
                    parts[i] = "Positive"
                else:
                    parts[i] = f"{species}/Positive"
                found_neg = True
                break
        if found_neg:
            new_dir = "/".join(parts)
            if dir_path.startswith("/") and not new_dir.startswith("/"):
                new_dir = "/" + new_dir
            return os.path.join(new_dir, filename)
            
        return None

    def verify_placements(self):
        source = self.source_dir.get().strip()
        if not source:
            messagebox.showerror("Error", "Please select a source folder first.")
            return
        if not os.path.isdir(source):
            messagebox.showerror("Error", f"Source path is not a valid directory:\n{source}")
            return

        self.log_message("Starting folder placement verification...")

        try:
            txt_files, wav_files, groups, other_files = self._scan_and_group_source(source)

            # Filter for Complete Groups with NO duplicates (exactly 1 txt and 1 wav file)
            eligible_groups = {}
            for base, contents in groups.items():
                if len(contents['txt']) == 1 and len(contents['wav']) == 1:
                    eligible_groups[base] = {
                        'txt': contents['txt'][0],
                        'wav': contents['wav'][0]
                    }

            total_checked = len(eligible_groups)
            misplaced_count = 0
            misplaced_details = []
            movable_groups = []

            for base, paths in eligible_groups.items():
                txt_path = paths['txt']
                wav_path = paths['wav']
                
                # Check species in txt file
                species = self.check_file_species(txt_path)
                
                # If no target species detected, there is no placement rule to check
                if not species:
                    continue
                
                # Check placement
                txt_norm = txt_path.replace("\\", "/").lower()
                wav_norm = wav_path.replace("\\", "/").lower()
                
                group_issues = []
                for sp in species:
                    expected = f"{sp.lower()}/positive"
                    if expected not in txt_norm:
                        group_issues.append(f"TXT file is not in folder containing '{sp}/Positive' (actual: '{os.path.dirname(txt_path)}')")
                    if expected not in wav_norm:
                        group_issues.append(f"WAV file is not in folder containing '{sp}/Positive' (actual: '{os.path.dirname(wav_path)}')")
                
                if group_issues:
                    misplaced_count += 1
                    misplaced_details.append((base, txt_path, wav_path, species, group_issues))

                    # Check if currently in Negative folder
                    txt_in_neg = "/negative" in txt_norm
                    wav_in_neg = "/negative" in wav_norm
                    if txt_in_neg or wav_in_neg:
                        sp_list = sorted(list(species))
                        target_sp = sp_list[0]
                        txt_new = self.get_correct_path(txt_path, target_sp)
                        wav_new = self.get_correct_path(wav_path, target_sp)
                        if txt_new and wav_new:
                            movable_groups.append({
                                'base': base,
                                'txt_old': txt_path,
                                'txt_new': txt_new,
                                'wav_old': wav_path,
                                'wav_new': wav_new,
                                'species': target_sp
                            })

            # Report results
            self.log_message("Folder Placement Verification Completed:")
            self.log_message(f"  Checked {total_checked} complete, non-duplicate groups.")
            self.log_message(f"  Found {misplaced_count} misplaced groups.")

            if misplaced_count > 0:
                self.log_message("The following file groups are not in the correct folders:")
                for base, txt_path, wav_path, species, issues in misplaced_details:
                    self.log_message(f"  ❌ Group '{base}' (Species detected: {', '.join(species)}):")
                    self.log_message(f"     - TXT: {txt_path}")
                    self.log_message(f"     - WAV: {wav_path}")
                    for issue in issues:
                        self.log_message(f"     - ⚠️ Issue: {issue}")
                
                popup_msg = (
                    f"Placement verification completed.\n\n"
                    f"Checked Groups: {total_checked}\n"
                    f"⚠️ Misplaced Groups: {misplaced_count}\n"
                    f"📁 Movable Groups (in Negative folder): {len(movable_groups)}\n\n"
                    f"The list of misplaced files has been written to the Execution Log below."
                )
                
                if movable_groups:
                    popup_msg += f"\n\nDo you want to move the {len(movable_groups)} groups from 'Negative' to their correct 'Positive' folders?"
                    if messagebox.askyesno("Move Misplaced Files?", popup_msg):
                        self.log_message(f"Starting relocation of {len(movable_groups)} misplaced groups...")
                        moved_count = 0
                        error_count = 0
                        for g in movable_groups:
                            base_key = g['base']
                            t_old = g['txt_old']
                            t_new = g['txt_new']
                            w_old = g['wav_old']
                            w_new = g['wav_new']
                            sp = g['species']
                            try:
                                os.makedirs(os.path.dirname(t_new), exist_ok=True)
                                os.makedirs(os.path.dirname(w_new), exist_ok=True)
                                shutil.move(t_old, t_new)
                                shutil.move(w_old, w_new)
                                moved_count += 1
                                self.log_message(f"✅ Moved Group '{base_key}' to {sp}/Positive:")
                                self.log_message(f"   - TXT: '{os.path.basename(t_old)}' -> '{os.path.dirname(t_new)}'")
                                self.log_message(f"   - WAV: '{os.path.basename(w_old)}' -> '{os.path.dirname(w_new)}'")
                            except Exception as e:
                                error_count += 1
                                self.log_message(f"❌ Error moving Group '{base_key}': {e}")
                        
                        summary_msg = f"Relocation finished: Successfully moved {moved_count} groups. {error_count} errors occurred."
                        self.log_message(summary_msg)
                        messagebox.showinfo("Relocation Complete", summary_msg)
                else:
                    messagebox.showwarning("Placement Verification Issues", popup_msg)
            else:
                popup_msg = (
                    f"Placement verification completed successfully!\n\n"
                    f"Checked Groups: {total_checked}\n"
                    f"✅ All checked file groups are in their correct folders."
                )
                messagebox.showinfo("Placement Verification Success", popup_msg)

        except Exception as e:
            self.log_message(f"Error during placement verification: {e}")
            messagebox.showerror("Error", f"Failed to verify folder placements:\n{e}")

    def scan_files(self):
        # Clear existing preview
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.scanned_files.clear()

        source = self.source_dir.get().strip()
        if not source:
            messagebox.showerror("Error", "Please select a source folder.")
            return
        if not os.path.isdir(source):
            messagebox.showerror("Error", f"Source path is not a valid directory:\n{source}")
            return

        # Parse keywords
        kw_raw = self.keywords_str.get().strip()
        if not kw_raw:
            messagebox.showerror("Error", "Please enter at least one keyword.")
            return
        
        # Clean keywords list
        keywords = [kw.strip() for kw in kw_raw.split(",") if kw.strip()]
        if not keywords:
            messagebox.showerror("Error", "Please enter at least one valid keyword.")
            return

        self.log_message(f"Scanning source directory: '{source}'")
        self.log_message(f"Keywords: {keywords} | Mode: {self.match_mode.get()} | Scope: {self.search_scope.get()} (Case-sensitive: {self.case_sensitive.get()})")

        total_scanned = 0
        total_matched = 0

        # Scan for .txt files recursively
        try:
            for root_dir, dirs, files in os.walk(source):
                for file in files:
                    if file.lower().endswith(".txt"):
                        full_path = os.path.join(root_dir, file)
                        total_scanned += 1
                        
                        is_match, matched, err = self.check_file_match(
                            full_path, 
                            keywords, 
                            self.match_mode.get(), 
                            self.search_scope.get(), 
                            self.case_sensitive.get()
                        )

                        if err:
                            self.log_message(f"Warning: Failed to read '{file}': {err}")
                            continue

                        if is_match:
                            total_matched += 1
                            size_kb = round(os.path.getsize(full_path) / 1024, 2)
                            matched_str = ", ".join(matched)
                            
                            # Show the relative path in the GUI to clarify subfolder locations
                            rel_path = os.path.relpath(full_path, source)
                            
                            # Store in state using full_path as unique key
                            self.scanned_files[full_path] = {
                                "filename": file,
                                "path": full_path,
                                "size_kb": size_kb,
                                "matched_keywords": matched_str,
                                "status": "Ready to Move"
                            }

                            # Insert into tree view
                            self.tree.insert(
                                "", 
                                tk.END, 
                                iid=full_path, 
                                values=(rel_path, f"{size_kb:.2f}", matched_str, "Ready to Move"),
                                tags=("matched",)
                            )
        except Exception as e:
            self.log_message(f"Error scanning files: {e}")
            messagebox.showerror("Error", f"Failed to list directory content:\n{e}")
            return

        summary = f"Scan finished: scanned {total_scanned} files, found {total_matched} matches."
        self.summary_lbl.configure(text=summary, font=("Helvetica Neue", 10, "normal"))
        self.log_message(summary)

        if total_matched == 0:
            messagebox.showinfo("Scan Completed", "No matching files were found.")

    def move_files(self):
        if not self.scanned_files:
            messagebox.showwarning("Warning", "No matching files to move. Please scan a source directory first.")
            return

        dest = self.dest_dir.get().strip()
        if not dest:
            messagebox.showerror("Error", "Please select a destination folder.")
            return

        # Attempt to create destination folder if it doesn't exist
        if not os.path.exists(dest):
            create_folder = messagebox.askyesno(
                "Create Folder?", 
                f"Destination directory does not exist:\n{dest}\n\nDo you want to create it?"
            )
            if create_folder:
                try:
                    os.makedirs(dest)
                    self.log_message(f"Created destination directory: {dest}")
                except Exception as e:
                    self.log_message(f"Error creating destination folder: {e}")
                    messagebox.showerror("Error", f"Failed to create destination folder:\n{e}")
                    return
            else:
                self.log_message("Move operation cancelled (destination does not exist).")
                return

        # Double check moving into the same folder
        source = self.source_dir.get().strip()
        if os.path.abspath(source) == os.path.abspath(dest):
            messagebox.showerror("Error", "Source and Destination folders cannot be the same!")
            self.log_message("Error: Source and Destination directories are identical.")
            return

        confirm_move = messagebox.askyesno(
            "Confirm Move",
            f"Are you sure you want to move {len(self.scanned_files)} matching files to:\n{dest}?"
        )
        if not confirm_move:
            self.log_message("Move operation cancelled by user.")
            return

        self.log_message(f"Starting file move process to: '{dest}'")
        
        moved_count = 0
        error_count = 0

        for file_key, info in list(self.scanned_files.items()):
            src_path = info["path"]
            orig_filename = info["filename"]
            
            # Avoid naming collisions by auto-incrementing filenames
            dest_path = os.path.join(dest, orig_filename)
            final_filename = orig_filename
            if os.path.exists(dest_path):
                base, ext = os.path.splitext(orig_filename)
                counter = 1
                while os.path.exists(os.path.join(dest, f"{base}_{counter}{ext}")):
                    counter += 1
                final_filename = f"{base}_{counter}{ext}"
                dest_path = os.path.join(dest, final_filename)
                self.log_message(f"Collision detected for '{orig_filename}': Renaming to '{final_filename}' in destination.")

            try:
                # Move the file
                shutil.move(src_path, dest_path)
                moved_count += 1
                
                # Update item in tree
                self.tree.item(
                    file_key, 
                    values=(os.path.relpath(dest_path, dest), f"{info['size_kb']:.2f}", info["matched_keywords"], "Successfully Moved"),
                    tags=("moved",)
                )
                
                # Remove from scan list so we don't move it again
                self.scanned_files.pop(file_key)
                self.log_message(f"Moved: '{orig_filename}' -> '{final_filename}'")
            except Exception as e:
                error_count += 1
                self.tree.item(
                    file_key,
                    values=(os.path.relpath(src_path, source), f"{info['size_kb']:.2f}", info["matched_keywords"], "Failed to Move"),
                    tags=("error",)
                )
                self.log_message(f"Error moving file '{orig_filename}': {e}")

        summary = f"Move execution finished: {moved_count} files moved successfully. {error_count} errors."
        self.summary_lbl.configure(text=summary)
        self.log_message(summary)
        
        # Color transition success button
        if error_count == 0 and moved_count > 0:
            self.move_btn.configure(bg=self.accent_green)
            self.root.after(3000, lambda: self.move_btn.configure(bg=self.accent_blue))
            messagebox.showinfo("Success", f"All files ({moved_count}) moved successfully!")
        elif moved_count > 0:
            messagebox.showwarning("Finished with Warnings", f"{moved_count} files moved, but {error_count} failures occurred. See execution log.")

def main():
    root = tk.Tk()
    app = KeywordFileMoverApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
