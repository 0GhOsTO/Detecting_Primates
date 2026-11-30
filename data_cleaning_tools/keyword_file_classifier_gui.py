#!/usr/bin/env python3
"""
Primate Audio & Annotation Classifier GUI
Scans a source directory for WAV and TXT pairs, screens for duplicates/unpaired files,
filters against another directory, and copies valid calls to categorized folders
based on annotation keywords.
"""

import os
import sys
import re
import shutil
import time
import threading
from collections import defaultdict
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import tkinter.scrolledtext as scrolledtext

class KeywordFileClassifierApp:
    def __init__(self, root):
        self.root = root
        self.root.title("📁 Primate Audio & Annotation Classifier")
        self.root.geometry("1000x780")
        
        # Check platform for cursor setting
        self.is_mac = self.root.tk.call("tk", "windowingsystem") == "aqua"
        self.cursor_type = "pointinghand" if self.is_mac else "hand2"

        # --- Premium Light Mode Palette (Cohesive with Duplicate Viewer) ---
        self.bg_main = "#f5f5f7"          # Light main background (macOS light gray)
        self.bg_card = "#ffffff"          # White card background
        self.bg_card_inner = "#f5f5f7"    # Sub-containers/inputs background (light grey)
        self.bg_hover = "#e5e5ea"         # Hover state background (subtle light grey)
        self.fg_dark = "#1d1d1f"          # Dark primary text
        self.fg_muted = "#86868b"         # Muted gray text
        self.accent_blue = "#007aff"      # macOS blue
        self.accent_blue_hover = "#0062cc"
        self.accent_green = "#34c759"     # Success green
        self.accent_green_hover = "#28a745"
        self.accent_red = "#ff3b30"       # Error red
        self.border_color = "#d1d1d6"     # Card border (light grey)

        self.root.configure(bg=self.bg_main)

        # --- App State Variables ---
        self.source_dir = tk.StringVar()
        self.filter_dir = tk.StringVar()
        self.dest_dir = tk.StringVar()
        
        self.is_running = False

        # Set Custom Styling
        self.setup_styles()

        # Build Layout
        self.create_layout()

        # Force drawing update on macOS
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

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        # Configure base styles
        style.configure(".", background=self.bg_main, foreground=self.fg_dark)
        style.configure("TFrame", background=self.bg_main)
        style.configure("Card.TFrame", background=self.bg_card, borderwidth=1, relief="solid", bordercolor=self.border_color, lightcolor=self.border_color, darkcolor=self.border_color)
        
        # Configure labels
        style.configure("TLabel", background=self.bg_main, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        style.configure("Card.TLabel", background=self.bg_card, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        
        style.configure("Header.TLabel", background=self.bg_card, font=("Helvetica Neue", 12, "bold"), foreground=self.fg_dark)
        style.configure("Title.TLabel", background=self.bg_main, font=("Helvetica Neue", 18, "bold"), foreground=self.fg_dark)
        style.configure("Subtitle.TLabel", background=self.bg_main, font=("Helvetica Neue", 10), foreground=self.fg_muted)
        
        # Configure entries
        style.configure("TEntry", fieldbackground=self.bg_card_inner, foreground=self.fg_dark, insertcolor=self.fg_dark, font=("Helvetica Neue", 10))
        
        # Configure Progressbar
        style.configure("TProgressbar", thickness=15, troughcolor=self.bg_card_inner, bordercolor=self.border_color)

        # Tab notebook styling
        style.configure("TNotebook", background=self.bg_main, borderwidth=0)
        style.configure("TNotebook.Tab", background=self.bg_card_inner, foreground=self.fg_muted, padding=(12, 6), font=("Helvetica Neue", 10))
        style.map("TNotebook.Tab", 
                  background=[("selected", self.bg_card)], 
                  foreground=[("selected", self.fg_dark)])

        # Treeview styling
        style.configure("Treeview", 
                        background=self.bg_card, 
                        fieldbackground=self.bg_card, 
                        foreground=self.fg_dark, 
                        borderwidth=0, 
                        rowheight=24,
                        font=("Helvetica Neue", 9))
        style.configure("Treeview.Heading", 
                        background=self.bg_card_inner, 
                        foreground=self.fg_dark, 
                        relief="flat", 
                        font=("Helvetica Neue", 9, "bold"))
        style.map("Treeview", 
                  background=[("selected", self.accent_blue)], 
                  foreground=[("selected", "#ffffff")])

        # Scrollbar styles
        style.configure("TScrollbar", arrowcolor=self.fg_muted, bordercolor=self.border_color, troughcolor=self.bg_main)

    def create_layout(self):
        # 1. Header Area
        header_frame = ttk.Frame(self.root, padding=(20, 15, 20, 5))
        header_frame.pack(fill=tk.X)
        
        title_lbl = ttk.Label(header_frame, text="📁 Primate Audio & Annotation Classifier", style="Title.TLabel")
        title_lbl.pack(anchor=tk.W)
        
        subtitle_lbl = ttk.Label(header_frame, text="Sort, filter and classify bioacoustic WAV and TXT pairs based on annotation contents.", style="Subtitle.TLabel")
        subtitle_lbl.pack(anchor=tk.W, pady=(2, 0))

        # 2. Directories Inputs - Three Columns Layout
        dir_container = ttk.Frame(self.root)
        dir_container.pack(fill=tk.X, padx=20, pady=(5, 5))
        
        # Column 1: Source path configuration card
        col1_card = ttk.Frame(dir_container, padding=12, style="Card.TFrame")
        col1_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
        col1_card.configure(borderwidth=1, relief="solid")
        
        ttk.Label(col1_card, text="📂 Source Folder", font=("Helvetica Neue", 11, "bold"), background=self.bg_card).pack(anchor=tk.W, pady=(0, 4))
        ttk.Label(col1_card, text="Select folder to scan for WAV & TXT pairs.", font=("Helvetica Neue", 8), background=self.bg_card, foreground=self.fg_muted).pack(anchor=tk.W, pady=(0, 6))
        
        self.entry_source = ttk.Entry(col1_card, textvariable=self.source_dir)
        self.entry_source.pack(fill=tk.X, pady=(0, 8))
        
        self.create_custom_button(col1_card, "Browse...", "#cde2ff", "black", lambda: self.browse_folder(self.source_dir), font=("Helvetica Neue", 9, "bold"), pady=4).pack(fill=tk.X)

        # Column 2: Filter path configuration card
        col2_card = ttk.Frame(dir_container, padding=12, style="Card.TFrame")
        col2_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=3)
        col2_card.configure(borderwidth=1, relief="solid")
        
        ttk.Label(col2_card, text="🔍 Filter Folder", font=("Helvetica Neue", 11, "bold"), background=self.bg_card).pack(anchor=tk.W, pady=(0, 4))
        ttk.Label(col2_card, text="Select folder to exclude matches from copying.", font=("Helvetica Neue", 8), background=self.bg_card, foreground=self.fg_muted).pack(anchor=tk.W, pady=(0, 6))
        
        self.entry_filter = ttk.Entry(col2_card, textvariable=self.filter_dir)
        self.entry_filter.pack(fill=tk.X, pady=(0, 8))
        
        self.create_custom_button(col2_card, "Browse...", "#cde2ff", "black", lambda: self.browse_folder(self.filter_dir), font=("Helvetica Neue", 9, "bold"), pady=4).pack(fill=tk.X)

        # Column 3: Output path configuration card
        col3_card = ttk.Frame(dir_container, padding=12, style="Card.TFrame")
        col3_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0))
        col3_card.configure(borderwidth=1, relief="solid")
        
        ttk.Label(col3_card, text="💾 Output Folder", font=("Helvetica Neue", 11, "bold"), background=self.bg_card).pack(anchor=tk.W, pady=(0, 4))
        ttk.Label(col3_card, text="Directory where subfolders will be created.", font=("Helvetica Neue", 8), background=self.bg_card, foreground=self.fg_muted).pack(anchor=tk.W, pady=(0, 6))
        
        self.entry_dest = ttk.Entry(col3_card, textvariable=self.dest_dir)
        self.entry_dest.pack(fill=tk.X, pady=(0, 8))
        
        self.create_custom_button(col3_card, "Browse...", "#cde2ff", "black", lambda: self.browse_folder(self.dest_dir), font=("Helvetica Neue", 9, "bold"), pady=4).pack(fill=tk.X)

        # 3. Step Progress Stages Indicator Card
        step_card = ttk.Frame(self.root, padding=10, style="Card.TFrame")
        step_card.pack(fill=tk.X, padx=20, pady=(5, 5))
        step_card.configure(borderwidth=1, relief="solid")
        
        ttk.Label(step_card, text="📋 Classification Progress Stages", font=("Helvetica Neue", 10, "bold"), background=self.bg_card).pack(anchor=tk.W, pady=(0, 6))
        
        steps_row = ttk.Frame(step_card, style="Card.TFrame")
        steps_row.pack(fill=tk.X)
        
        self.lbl_step1 = ttk.Label(steps_row, text="1. Scan Source: Pending", font=("Helvetica Neue", 9, "bold"), background=self.bg_card, foreground=self.fg_muted)
        self.lbl_step1.pack(side=tk.LEFT, expand=True)
        
        ttk.Label(steps_row, text="➔", font=("Helvetica Neue", 10), background=self.bg_card, foreground=self.fg_muted).pack(side=tk.LEFT)
        
        self.lbl_step2 = ttk.Label(steps_row, text="2. Isolate Pairs: Pending", font=("Helvetica Neue", 9, "bold"), background=self.bg_card, foreground=self.fg_muted)
        self.lbl_step2.pack(side=tk.LEFT, expand=True)
        
        ttk.Label(steps_row, text="➔", font=("Helvetica Neue", 10), background=self.bg_card, foreground=self.fg_muted).pack(side=tk.LEFT)
        
        self.lbl_step3 = ttk.Label(steps_row, text="3. Apply Filter: Pending", font=("Helvetica Neue", 9, "bold"), background=self.bg_card, foreground=self.fg_muted)
        self.lbl_step3.pack(side=tk.LEFT, expand=True)
        
        ttk.Label(steps_row, text="➔", font=("Helvetica Neue", 10), background=self.bg_card, foreground=self.fg_muted).pack(side=tk.LEFT)
        
        self.lbl_step4 = ttk.Label(steps_row, text="4. Copy & Classify: Pending", font=("Helvetica Neue", 9, "bold"), background=self.bg_card, foreground=self.fg_muted)
        self.lbl_step4.pack(side=tk.LEFT, expand=True)

        # 4. Action Frame (Control Button and Progress Bar)
        ctrl_frame = ttk.Frame(self.root, padding=(20, 5, 20, 10))
        ctrl_frame.pack(fill=tk.X)
        
        self.btn_process = self.create_custom_button(ctrl_frame, "⚡ Start Classification & Copying", "#d2f8d2", "black", self.start_processing_thread, font=("Helvetica Neue", 11, "bold"), pady=6)
        self.btn_process.pack(side=tk.LEFT, padx=(0, 10))
        
        self.btn_verify = self.create_custom_button(ctrl_frame, "🔍 Verify Folder Layout", "#ffe0b2", "black", self.start_verification_thread, font=("Helvetica Neue", 11, "bold"), pady=6)
        self.btn_verify.pack(side=tk.LEFT, padx=(0, 10))
        
        self.btn_sync_context = self.create_custom_button(ctrl_frame, "🔄 Sync Selection Contexts", "#d1c4e9", "black", self.start_sync_context_thread, font=("Helvetica Neue", 11, "bold"), pady=6)
        self.btn_sync_context.pack(side=tk.LEFT, padx=(0, 10))
        
        self.progress_bar = ttk.Progressbar(ctrl_frame, mode="determinate")
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 4. Main Tab Control Panel
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=(5, 10))

        # Tab 1: Progress & Logs
        tab_log = ttk.Frame(self.notebook, style="Card.TFrame")
        self.notebook.add(tab_log, text="📝 Process Logs")
        
        self.log_viewer = scrolledtext.ScrolledText(tab_log, 
                                                    bg=self.bg_card, 
                                                    fg=self.fg_dark, 
                                                    insertbackground=self.fg_dark,
                                                    selectbackground=self.accent_blue,
                                                    selectforeground="#ffffff",
                                                    font=("Menlo", 9), 
                                                    highlightthickness=0, 
                                                    bd=0)
        self.log_viewer.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        self.log_viewer.configure(state=tk.DISABLED)

        # Tab 2: Excluded Files List (Treeview)
        tab_excluded = ttk.Frame(self.notebook, style="Card.TFrame")
        self.notebook.add(tab_excluded, text="🚫 Excluded Files (Unpaired/Duplicates)")
        
        tree_ex_frame = ttk.Frame(tab_excluded, style="Card.TFrame")
        tree_ex_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        
        self.tree_excluded = ttk.Treeview(tree_ex_frame, columns=("type", "issue", "paths"), show="headings", selectmode="browse")
        self.tree_excluded.heading("type", text="Category")
        self.tree_excluded.column("type", width=90, anchor=tk.CENTER)
        self.tree_excluded.heading("issue", text="Issue Description")
        self.tree_excluded.column("issue", width=180, anchor=tk.W)
        self.tree_excluded.heading("paths", text="Located Paths")
        self.tree_excluded.column("paths", width=480, anchor=tk.W)
        self.tree_excluded.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        tree_ex_scroll = ttk.Scrollbar(tree_ex_frame, orient="vertical", command=self.tree_excluded.yview)
        self.tree_excluded.configure(yscrollcommand=tree_ex_scroll.set)
        tree_ex_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Tab 3: Filtered Out Files List (Treeview)
        tab_filtered = ttk.Frame(self.notebook, style="Card.TFrame")
        self.notebook.add(tab_filtered, text="⏭ Filtered Out Files (Matching Filter Folder)")
        
        tree_fl_frame = ttk.Frame(tab_filtered, style="Card.TFrame")
        tree_fl_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        
        self.tree_filtered = ttk.Treeview(tree_fl_frame, columns=("prefix", "wav_path", "txt_path"), show="headings", selectmode="browse")
        self.tree_filtered.heading("prefix", text="Base Prefix")
        self.tree_filtered.column("prefix", width=180, anchor=tk.W)
        self.tree_filtered.heading("wav_path", text="WAV File Location")
        self.tree_filtered.column("wav_path", width=280, anchor=tk.W)
        self.tree_filtered.heading("txt_path", text="TXT File Location")
        self.tree_filtered.column("txt_path", width=280, anchor=tk.W)
        self.tree_filtered.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        tree_fl_scroll = ttk.Scrollbar(tree_fl_frame, orient="vertical", command=self.tree_filtered.yview)
        self.tree_filtered.configure(yscrollcommand=tree_fl_scroll.set)
        tree_fl_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # 5. Status Footer
        self.status_frame = ttk.Frame(self.root, padding=(20, 3, 20, 3))
        self.status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.status_lbl = ttk.Label(self.status_frame, text="Ready. Select directories and start process.", style="Subtitle.TLabel")
        self.status_lbl.pack(side=tk.LEFT)

    def create_custom_button(self, parent, text, bg_color, fg_color, command, font=("Helvetica Neue", 10), padx=8, pady=4):
        btn = tk.Button(parent, text=text, bg=bg_color, fg=fg_color, activebackground=bg_color, activeforeground=fg_color,
                        relief="flat", bd=0, highlightthickness=0, font=font, cursor=self.cursor_type,
                        command=command, padx=padx, pady=pady)
        return btn

    def browse_folder(self, var):
        selected = filedialog.askdirectory(initialdir=os.path.dirname(os.path.abspath(__file__)), title="Select Directory")
        if selected:
            var.set(selected)

    def log(self, text):
        self.log_viewer.configure(state=tk.NORMAL)
        self.log_viewer.insert(tk.END, text + "\n")
        self.log_viewer.see(tk.END)
        self.log_viewer.configure(state=tk.DISABLED)

    def get_base_prefix(self, filename):
        base = filename
        if base.lower().endswith(".txt"):
            base = base[:-4]
        elif base.lower().endswith(".wav"):
            base = base[:-4]
            
        suffixes = [".table.1.selections", ".table.2.selections", ".selections", ".table.1", ".table.2"]
        for suff in suffixes:
            if base.lower().endswith(suff):
                base = base[:-len(suff)]
                
        match = re.match(r"^(.*_\d+(?:\.\d+)?s_\d+(?:\.\d+)?s)", base)
        if match:
            return match.group(1)
        return base

    def start_processing_thread(self):
        if self.is_running:
            return
            
        source = self.source_dir.get()
        filter_path = self.filter_dir.get()
        dest = self.dest_dir.get()

        if not source or not os.path.exists(source):
            messagebox.showerror("Error", "Please select a valid Source Folder Directory.")
            return
        if not filter_path or not os.path.exists(filter_path):
            messagebox.showerror("Error", "Please select a valid Filter Folder Directory.")
            return
        if not dest:
            messagebox.showerror("Error", "Please select a Destination Folder Directory.")
            return

        # Start background processing thread
        thread = threading.Thread(target=self.process_files, args=(source, filter_path, dest), daemon=True)
        thread.start()

    def start_verification_thread(self):
        if self.is_running:
            return
            
        source = self.source_dir.get()
        filter_path = self.filter_dir.get()
        dest = self.dest_dir.get()

        if not source or not os.path.exists(source):
            messagebox.showerror("Error", "Please select a valid Source Folder Directory.")
            return
        if not filter_path or not os.path.exists(filter_path):
            messagebox.showerror("Error", "Please select a valid Filter Folder Directory.")
            return
        if not dest:
            messagebox.showerror("Error", "Please select a Destination Folder Directory.")
            return

        # Start background verification thread
        thread = threading.Thread(target=self.verify_layouts, args=(source, filter_path, dest), daemon=True)
        thread.start()

    def start_sync_context_thread(self):
        if self.is_running:
            return
            
        source = self.source_dir.get()
        filter_path = self.filter_dir.get()
        dest = self.dest_dir.get()

        if not source or not os.path.exists(source):
            messagebox.showerror("Error", "Please select a valid Source Folder Directory.")
            return
        if not filter_path or not os.path.exists(filter_path):
            messagebox.showerror("Error", "Please select a valid Filter Folder Directory.")
            return
        if not dest:
            messagebox.showerror("Error", "Please select a Destination Folder Directory.")
            return

        # Start background sync thread
        thread = threading.Thread(target=self.sync_contexts, args=(source, filter_path, dest), daemon=True)
        thread.start()

    def update_step_status(self, step_idx, status):
        # status: "pending", "active", "done", "failed"
        lbls = [self.lbl_step1, self.lbl_step2, self.lbl_step3, self.lbl_step4]
        titles = ["1. Scan Source", "2. Isolate Pairs", "3. Apply Filter", "4. Copy & Classify"]
        
        colors = {
            "pending": self.fg_muted,
            "active": self.accent_blue,
            "done": self.accent_green,
            "failed": self.accent_red
        }
        symbols = {
            "pending": "⚫ Pending",
            "active": "🔵 Active",
            "done": "🟢 Done",
            "failed": "🔴 Failed"
        }
        
        lbl = lbls[step_idx - 1]
        title = titles[step_idx - 1]
        lbl.configure(text=f"{title}: {symbols[status]}", foreground=colors[status])

    def process_files(self, source, filter_path, dest):
        self.is_running = True
        self.btn_process.configure(state=tk.DISABLED, bg="#e5e5ea", fg="#86868b")
        self.btn_verify.configure(state=tk.DISABLED, bg="#e5e5ea", fg="#86868b")
        self.btn_sync_context.configure(state=tk.DISABLED, bg="#e5e5ea", fg="#86868b")
        
        # Reset visual step statuses
        self.update_step_status(1, "pending")
        self.update_step_status(2, "pending")
        self.update_step_status(3, "pending")
        self.update_step_status(4, "pending")
        
        # Clear previous trees and logs
        self.log_viewer.configure(state=tk.NORMAL)
        self.log_viewer.delete("1.0", tk.END)
        self.log_viewer.configure(state=tk.DISABLED)
        
        for item in self.tree_excluded.get_children():
            self.tree_excluded.delete(item)
        for item in self.tree_filtered.get_children():
            self.tree_filtered.delete(item)

        self.progress_bar["value"] = 0
        self.status_lbl.configure(text="Scanning source directory...")
        
        # List to accumulate all excluded/skipped files for the CSV summary
        csv_records = []

        # Step 1: Scan Source
        self.update_step_status(1, "active")
        self.log("[Stage 1] Scanning source directory recursively...")
        
        prefix_files = defaultdict(list)
        total_scanned = 0
        
        try:
            for root, dirs, files in os.walk(source):
                if "__pycache__" in root or ".git" in root:
                    continue
                for fname in files:
                    ext = os.path.splitext(fname)[1].lower()
                    if ext in (".wav", ".txt"):
                        total_scanned += 1
                        full_path = os.path.join(root, fname)
                        prefix = self.get_base_prefix(fname)
                        prefix_files[prefix].append(full_path)
            
            self.log(f"Scanned {total_scanned} files. Grouped into {len(prefix_files)} unique prefixes.")
            self.update_step_status(1, "done")
        except Exception as e:
            self.log(f"ERROR: Failed to scan source folder: {e}")
            self.update_step_status(1, "failed")
            self.reset_ui("Scan failed.")
            return

        # Step 2: Group isolation (duplicates and unpaired)
        self.update_step_status(2, "active")
        self.log("\n[Stage 1] Isolating valid pairs, duplicates, and unpaired files...")
        
        valid_pairs = {}
        unpaired_groups = []
        duplicate_groups = []
        
        for prefix, paths in prefix_files.items():
            wavs = [p for p in paths if p.lower().endswith(".wav")]
            txts = [p for p in paths if p.lower().endswith(".txt")]
            
            # Check duplicate status
            if len(wavs) > 1 or len(txts) > 1:
                duplicate_groups.append((prefix, paths, wavs, txts))
                # Add to CSV summary list
                wavs_str = "; ".join(wavs)
                txts_str = "; ".join(txts)
                csv_records.append([prefix, "Source Duplicates (Excluded)", wavs_str, txts_str])
            # Check unpaired status
            elif len(wavs) == 0 or len(txts) == 0:
                unpaired_groups.append((prefix, paths))
                # Add to CSV summary list
                wavs_str = wavs[0] if wavs else "None"
                txts_str = txts[0] if txts else "None"
                csv_records.append([prefix, "Source Unpaired (Excluded)", wavs_str, txts_str])
            # Valid Pair
            else:
                valid_pairs[prefix] = (wavs[0], txts[0])

        self.log(f"Found {len(valid_pairs)} fully-paired clean calls.")
        self.log(f"Found {len(duplicate_groups)} duplicated groups (excluded).")
        self.log(f"Found {len(unpaired_groups)} unpaired files (excluded).")
        
        # Populate Excluded tab
        for prefix, paths, wavs, txts in duplicate_groups:
            issue = f"Duplicate ({len(wavs)} WAVs, {len(txts)} TXTs)"
            paths_str = ", ".join([os.path.basename(p) for p in paths])
            self.tree_excluded.insert("", "end", values=("Combined", issue, f"{prefix}: [{paths_str}]"))
            
        for prefix, paths in unpaired_groups:
            issue = "Unpaired File"
            paths_str = ", ".join([os.path.basename(p) for p in paths])
            self.tree_excluded.insert("", "end", values=("Single", issue, f"{prefix}: [{paths_str}]"))

        self.update_step_status(2, "done")

        # Step 3: Scan & Apply Filter
        self.update_step_status(3, "active")
        self.status_lbl.configure(text="Scanning filter folder...")
        self.log("\n[Stage 2] Scanning filter folder recursively...")
        
        filter_prefixes = set()
        filter_count = 0
        try:
            for root, dirs, files in os.walk(filter_path):
                if "__pycache__" in root or ".git" in root:
                    continue
                for fname in files:
                    ext = os.path.splitext(fname)[1].lower()
                    if ext in (".wav", ".txt"):
                        filter_count += 1
                        prefix = self.get_base_prefix(fname)
                        filter_prefixes.add(prefix)
            self.log(f"Scanned {filter_count} files in filter folder. Gathered {len(filter_prefixes)} base prefix names.")
        except Exception as e:
            self.log(f"ERROR: Failed to scan filter folder: {e}")
            self.update_step_status(3, "failed")
            self.reset_ui("Filter scan failed.")
            return

        self.log("\n[Stage 2] Screening valid pairs against filter prefixes...")
        
        copy_queue = {}
        filtered_out = {}
        
        for prefix, pair in valid_pairs.items():
            if prefix in filter_prefixes:
                filtered_out[prefix] = pair
                # Add to CSV summary list
                csv_records.append([prefix, "Matched Filter Folder", pair[0], pair[1]])
            else:
                copy_queue[prefix] = pair
                
        self.log(f"Filtered out {len(filtered_out)} call pairs that matched the filter path.")
        self.log(f"Copy Queue holds {len(copy_queue)} clean pairs to be copied and classified.")
        
        # Populate Filtered Out Tab
        for prefix, (wav, txt) in sorted(filtered_out.items()):
            self.tree_filtered.insert("", "end", values=(prefix, os.path.relpath(wav, source), os.path.relpath(txt, source)))

        self.update_step_status(3, "done")

        # Step 4: Classification & Copying
        self.update_step_status(4, "active")
        
        if not copy_queue:
            self.log("\n[Stage 3] Copy Queue is empty. No files to copy.")
            self.update_step_status(4, "done")
            self.write_summary_csv(dest, csv_records)
            self.reset_ui("Complete. 0 files copied.")
            return

        self.status_lbl.configure(text="Classifying and copying files...")
        self.log("\n[Stage 3] Beginning file copy and classification...")
        
        # Initialize category count statistics
        stats = {"GIB": 0, "RLM": 0, "ORR": 0, "Negatives": 0}
        
        total_to_copy = len(copy_queue)
        completed_count = 0
        copied_count = 0
        
        for prefix, (wav_path, txt_path) in copy_queue.items():
            # Classify based on TXT annotation content
            category = "Negatives"
            try:
                content = ""
                for encoding in ("utf-8", "latin-1", "cp1252"):
                    try:
                        with open(txt_path, "r", encoding=encoding) as f:
                            content = f.read().lower()
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    with open(txt_path, "r", errors="ignore") as f:
                        content = f.read().lower()
                        
                # Classification keyword rules
                if "gibbon" in content:
                    category = "GIB"
                elif "red leaf monkey" in content or "red leaf monnkey" in content or "red leaf" in content:
                    category = "RLM"
                elif "pongo" in content:
                    category = "ORR"
                    
            except Exception as e:
                self.log(f"WARNING: Error reading selections {os.path.basename(txt_path)}: {e}. Defaulting to Negatives.")
                
            # Dynamic output path mapping
            rel_dir = os.path.relpath(os.path.dirname(wav_path), source)
            if rel_dir == ".":
                components = []
            else:
                components = rel_dir.replace("\\", "/").split("/")
                
            # Filter out "Positive" and "Negative" variations (case-insensitive)
            strip_names = {"positive", "positives", "negative", "negatives"}
            filtered_components = [comp for comp in components if comp.lower() not in strip_names]
            
            # Replace the first component with the category name
            if filtered_components:
                filtered_components[0] = category
            else:
                filtered_components = [category]
                
            dest_cat_dir = os.path.join(dest, *filtered_components)
            
            # Check target directory existence and create on the fly
            if not os.path.exists(dest_cat_dir):
                try:
                    os.makedirs(dest_cat_dir)
                except Exception as e:
                    self.log(f"ERROR: Failed to create directory {dest_cat_dir}: {e}")
                    self.update_step_status(4, "failed")
                    self.reset_ui("Directory creation failed.")
                    return

            # Bounce back checks
            dest_wav_path = os.path.join(dest_cat_dir, os.path.basename(wav_path))
            dest_txt_path = os.path.join(dest_cat_dir, os.path.basename(txt_path))
            
            if os.path.exists(dest_wav_path) or os.path.exists(dest_txt_path):
                self.log(f"Skipped (Already Exists in Destination) -> {prefix}")
                csv_records.append([prefix, "Already Exists in Destination", wav_path, txt_path])
                completed_count += 1
                continue

            # Perform copying
            try:
                shutil.copy2(wav_path, dest_cat_dir)
                shutil.copy2(txt_path, dest_cat_dir)
                stats[category] += 1
                copied_count += 1
                self.log(f"Copied [{category}] -> {prefix}")
            except Exception as e:
                self.log(f"ERROR: Failed to copy {prefix} to {category}: {e}")
                
            completed_count += 1
            progress_pct = (completed_count / total_to_copy) * 100
            self.progress_bar["value"] = progress_pct
            self.status_lbl.configure(text=f"Copying files... {completed_count}/{total_to_copy} ({progress_pct:.1f}%)")
            self.root.update_idletasks()

        # Write CSV output file
        self.write_summary_csv(dest, csv_records)

        # Summary Log
        self.log("\n=================== PROCESS SUMMARY ===================")
        self.log(f"Total Scanned Files in Source: {total_scanned}")
        self.log(f"Excluded Duplicates Groups:    {len(duplicate_groups)}")
        self.log(f"Excluded Unpaired Files:       {len(unpaired_groups)}")
        self.log(f"Excluded Filtered Groups:      {len(filtered_out)}")
        self.log(f"Skipped Already Existing:      {len([r for r in csv_records if r[1] == 'Already Exists in Destination'])}")
        self.log("-------------------------------------------------------")
        self.log("Successful Classified Copies:")
        self.log(f" - Gibbon (GIB):              {stats['GIB']} pairs")
        self.log(f" - Red Leaf Monkey (RLM):     {stats['RLM']} pairs")
        self.log(f" - Pongo (ORR):               {stats['ORR']} pairs")
        self.log(f" - Negatives:                 {stats['Negatives']} pairs")
        self.log(f"Total Call Pairs Copied:      {copied_count} pairs")
        self.log("=======================================================")

        self.update_step_status(4, "done")
        self.reset_ui(f"Process complete. Copied {copied_count} call pairs.")

    def write_summary_csv(self, dest, csv_records):
        import csv
        csv_path = os.path.join(dest, "filtered_out_summary.csv")
        try:
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Base Prefix", "Category/Reason", "Source WAV Path", "Source TXT Path"])
                for row in csv_records:
                    writer.writerow(row)
            self.log(f"\nSummary CSV generated: {csv_path}")
        except Exception as e:
            self.log(f"\nWARNING: Failed to write summary CSV: {e}")

    def verify_layouts(self, source, filter_path, dest):
        self.is_running = True
        self.btn_process.configure(state=tk.DISABLED, bg="#e5e5ea", fg="#86868b")
        self.btn_verify.configure(state=tk.DISABLED, bg="#e5e5ea", fg="#86868b")
        self.btn_sync_context.configure(state=tk.DISABLED, bg="#e5e5ea", fg="#86868b")

        # Clear logs
        self.log_viewer.configure(state=tk.NORMAL)
        self.log_viewer.delete("1.0", tk.END)
        self.log_viewer.configure(state=tk.DISABLED)

        self.progress_bar["value"] = 0
        self.status_lbl.configure(text="Running folder layout verification...")
        self.log("=== STARTING FOLDER LAYOUT VERIFICATION (READ-ONLY) ===")

        # Step 1: Scan Filter Folder (Ground Truth)
        self.log("[Stage 1] Scanning Filter Folder (Ground Truth) recursively...")
        filter_layouts = defaultdict(set)
        filter_count = 0
        try:
            for root, dirs, files in os.walk(filter_path):
                if "__pycache__" in root or ".git" in root:
                    continue
                for fname in files:
                    ext = os.path.splitext(fname)[1].lower()
                    if ext in (".wav", ".txt"):
                        filter_count += 1
                        prefix = self.get_base_prefix(fname)
                        parent_folder = os.path.basename(root)
                        filter_layouts[prefix].add(parent_folder)
            self.log(f"Scanned {filter_count} files in filter folder. Gathered layouts for {len(filter_layouts)} base prefix calls.")
        except Exception as e:
            self.log(f"ERROR: Failed to scan Filter folder: {e}")
            self.reset_ui("Verification failed.")
            return

        # Step 2: Scan Source Folder
        self.log("\n[Stage 2] Scanning Source Folder recursively...")
        source_layouts = defaultdict(set)
        source_count = 0
        try:
            for root, dirs, files in os.walk(source):
                if "__pycache__" in root or ".git" in root:
                    continue
                for fname in files:
                    ext = os.path.splitext(fname)[1].lower()
                    if ext in (".wav", ".txt"):
                        source_count += 1
                        prefix = self.get_base_prefix(fname)
                        parent_folder = os.path.basename(root)
                        source_layouts[prefix].add(parent_folder)
            self.log(f"Scanned {source_count} files in source folder. Gathered layouts for {len(source_layouts)} base prefix calls.")
        except Exception as e:
            self.log(f"ERROR: Failed to scan Source folder: {e}")
            self.reset_ui("Verification failed.")
            return

        # Step 3: Perform comparison and generate report
        self.log("\n[Stage 3] Comparing parent folder structures...")
        
        matches_count = 0
        mismatch_count = 0
        
        report_records = []
        
        # Compare prefixes present in Ground Truth (filter_layouts)
        all_filter_prefixes = sorted(filter_layouts.keys())
        
        for prefix in all_filter_prefixes:
            expected_set = filter_layouts[prefix]
            expected_folder = next(iter(expected_set)) if expected_set else "Unknown"
            
            # Note: "No need to track the Missing in Source" -> If prefix is not in source_layouts, we skip reporting it.
            if prefix in source_layouts:
                actual_set = source_layouts[prefix]
                actual_folder = next(iter(actual_set)) if actual_set else "Unknown"
                
                # Check match (if they share at least one parent folder name)
                if expected_set.intersection(actual_set):
                    status = "MATCH"
                    matches_count += 1
                else:
                    status = "MISMATCH"
                    mismatch_count += 1
                    self.log(f"❌ Mismatch -> Prefix: {prefix} | Expected: {expected_folder} | Actual: {actual_folder}")
                
                report_records.append([prefix, expected_folder, actual_folder, status])
                
        # Write CSV verification report
        import csv
        csv_path = os.path.join(dest, "layout_verification_report.csv")
        try:
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Base Prefix", "Expected Folder", "Actual Folder", "Status"])
                for row in report_records:
                    writer.writerow(row)
            self.log(f"\nVerification report generated: {csv_path}")
        except Exception as e:
            self.log(f"\nWARNING: Failed to write verification report CSV: {e}")
            
        self.progress_bar["value"] = 100

        # Summary Log
        self.log("\n=================== VERIFICATION SUMMARY ===================")
        self.log(f"Total Prefixes Checked (in Ground Truth): {len(all_filter_prefixes)}")
        self.log(f"Matched Folders:                          {matches_count}")
        self.log(f"Mismatched Folders:                       {mismatch_count}")
        self.log("============================================================")

        self.reset_ui(f"Verification complete. Matched: {matches_count}, Mismatch: {mismatch_count}.")

    def sync_contexts(self, source, filter_path, dest):
        self.is_running = True
        self.btn_process.configure(state=tk.DISABLED, bg="#e5e5ea", fg="#86868b")
        self.btn_verify.configure(state=tk.DISABLED, bg="#e5e5ea", fg="#86868b")
        self.btn_sync_context.configure(state=tk.DISABLED, bg="#e5e5ea", fg="#86868b")

        # Clear logs
        self.log_viewer.configure(state=tk.NORMAL)
        self.log_viewer.delete("1.0", tk.END)
        self.log_viewer.configure(state=tk.DISABLED)

        self.progress_bar["value"] = 0
        self.status_lbl.configure(text="Synchronizing selection table contexts...")
        self.log("=== STARTING SELECTION CONTEXT SYNCHRONIZATION (GROUND TRUTH: FILTER FOLDER) ===")

        # Step 1: Scan Filter Folder (Ground Truth)
        self.log("[Stage 1] Scanning Filter Folder (Ground Truth) recursively for .txt files...")
        filter_txts = {}
        filter_count = 0
        try:
            for root, dirs, files in os.walk(filter_path):
                if "__pycache__" in root or ".git" in root:
                    continue
                for fname in files:
                    if fname.lower().endswith(".txt"):
                        filter_count += 1
                        filter_txts[fname] = os.path.join(root, fname)
            self.log(f"Scanned {filter_count} selection text files in filter folder.")
        except Exception as e:
            self.log(f"ERROR: Failed to scan Filter folder: {e}")
            self.reset_ui("Context sync failed.")
            return

        # Step 2: Scan Source Folder
        self.log("\n[Stage 2] Scanning Source Folder recursively for .txt files...")
        source_txts = defaultdict(list)
        source_count = 0
        try:
            for root, dirs, files in os.walk(source):
                if "__pycache__" in root or ".git" in root:
                    continue
                for fname in files:
                    if fname.lower().endswith(".txt"):
                        source_count += 1
                        source_txts[fname].append(os.path.join(root, fname))
            self.log(f"Scanned {source_count} selection text files in source folder.")
        except Exception as e:
            self.log(f"ERROR: Failed to scan Source folder: {e}")
            self.reset_ui("Context sync failed.")
            return

        # Step 3: Compare and overwrite if different
        self.log("\n[Stage 3] Comparing file contents and synchronizing...")
        
        updated_count = 0
        unchanged_count = 0
        report_records = []
        
        all_filter_names = sorted(filter_txts.keys())
        total_to_check = len(all_filter_names)
        
        for idx, fname in enumerate(all_filter_names, 1):
            if fname in source_txts:
                filter_path_file = filter_txts[fname]
                
                # Read content from filter (ground truth)
                filter_content = None
                for encoding in ("utf-8", "utf-16", "latin-1", "cp1252"):
                    try:
                        with open(filter_path_file, "r", encoding=encoding) as f:
                            filter_content = f.read()
                        break
                    except Exception:
                        continue
                if filter_content is None:
                    try:
                        with open(filter_path_file, "r", errors="ignore") as f:
                            filter_content = f.read()
                    except Exception as e:
                        self.log(f"WARNING: Cannot read filter file {fname}: {e}")
                        continue
                
                # Check each matching file in source
                for src_path in source_txts[fname]:
                    src_content = None
                    src_encoding = "utf-8"
                    for encoding in ("utf-8", "utf-16", "latin-1", "cp1252"):
                        try:
                            with open(src_path, "r", encoding=encoding) as f:
                                src_content = f.read()
                                src_encoding = encoding
                            break
                        except Exception:
                            continue
                    if src_content is None:
                        try:
                            with open(src_path, "r", errors="ignore") as f:
                                src_content = f.read()
                                src_encoding = "utf-8"
                        except Exception as e:
                            self.log(f"WARNING: Cannot read source file {fname}: {e}")
                            continue
                            
                    # Overwrite if different
                    if src_content != filter_content:
                        try:
                            with open(src_path, "w", encoding=src_encoding) as f:
                                f.write(filter_content)
                            self.log(f"🔄 Synced: {src_path} (updated to match filter)")
                            report_records.append([fname, src_path, filter_path_file, "Updated"])
                            updated_count += 1
                        except Exception as e:
                            self.log(f"⚠️ ERROR writing to {src_path}: {e}")
                    else:
                        report_records.append([fname, src_path, filter_path_file, "Unchanged"])
                        unchanged_count += 1
                        
            # Update progress bar
            if total_to_check > 0:
                progress_pct = (idx / total_to_check) * 100
                self.progress_bar["value"] = progress_pct
                self.root.update_idletasks()

        # Write CSV report
        import csv
        csv_path = os.path.join(dest, "context_sync_report.csv")
        try:
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Filename", "Source File Path", "Filter File Path", "Status"])
                for row in report_records:
                    writer.writerow(row)
            self.log(f"\nContext sync report generated: {csv_path}")
        except Exception as e:
            self.log(f"\nWARNING: Failed to write context sync report CSV: {e}")
            
        self.progress_bar["value"] = 100

        # Summary Log
        self.log("\n=================== CONTEXT SYNC SUMMARY ===================")
        self.log(f"Total Matching Files Found:               {len(report_records)}")
        self.log(f"Files Updated (Different Content):        {updated_count}")
        self.log(f"Files Unchanged (Identical Content):      {unchanged_count}")
        self.log("============================================================")

        self.reset_ui(f"Sync complete. Updated: {updated_count}, Unchanged: {unchanged_count}.")

    def reset_ui(self, status_text):
        self.is_running = False
        self.btn_process.configure(state=tk.NORMAL, bg="#d2f8d2", fg="black")
        self.btn_verify.configure(state=tk.NORMAL, bg="#ffe0b2", fg="black")
        self.btn_sync_context.configure(state=tk.NORMAL, bg="#d1c4e9", fg="black")
        self.status_lbl.configure(text=status_text)
        messagebox.showinfo("Process Complete", status_text)


if __name__ == "__main__":
    root = tk.Tk()
    app = KeywordFileClassifierApp(root)
    root.mainloop()
