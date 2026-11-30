#!/usr/bin/env python3
import os
import re
import shutil
import random
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import tkinter.scrolledtext as scrolledtext
from datetime import datetime

class RandomPairMoverApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Random Pair File Mover & Copier")
        self.root.geometry("900x800")
        self.root.configure(bg="#f5f5f7")

        # Application state
        self.source_paths_dict = {}       # maps item_id (str) -> dict of path metadata
        self.path_id_counter = 0
        
        self.dest_dir = tk.StringVar()
        self.operation_type = tk.StringVar(value="copy")      # Default to copy!
        self.flatten_structure = tk.BooleanVar(value=False)   # Default to PRESERVE structure (False for flatten)!
        self.recursive_scan = tk.BooleanVar(value=True)
        self.conflict_policy = tk.StringVar(value="rename")    # "rename", "overwrite", "skip"

        self.selected_groups = []  # Subset of groups randomly sampled across all paths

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
        self.log_message("Application initialized. Add source paths to begin.")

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
        paned_window.add(container, weight=3)

        canvas = tk.Canvas(container, bg=self.bg_main, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        main_frame = ttk.Frame(canvas, padding=10)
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

        # Header Section (inside main_frame)
        header_frame = ttk.Frame(main_frame, style="TFrame")
        header_frame.pack(fill=tk.X, pady=(0, 10))

        title_label = ttk.Label(header_frame, text="Random Pair File Mover & Copier", style="Header.TLabel")
        title_label.pack(anchor=tk.W)

        subtitle_label = ttk.Label(header_frame, text="Select source directories, configure target counts per path, randomly sample audio/table pairs, and copy/move them.", style="Subtitle.TLabel")
        subtitle_label.pack(anchor=tk.W, pady=(2, 5))

        # 2. Source Paths Selection Card Frame
        sources_frame = ttk.LabelFrame(main_frame, text=" 1. Source Folders & Files ", padding=15, style="Card.TLabelframe")
        sources_frame.pack(fill=tk.X, pady=10)

        # Treeview for selected source paths
        list_frame = ttk.Frame(sources_frame, style="Card.TFrame")
        list_frame.grid(row=0, column=0, rowspan=4, sticky="nsew", padx=(0, 10))

        self.paths_tree = ttk.Treeview(list_frame, columns=("path", "pairs_found", "target"), show="headings", height=5)
        self.paths_tree.heading("path", text="Source Path")
        self.paths_tree.heading("pairs_found", text="Pairs Found")
        self.paths_tree.heading("target", text="Target Count")
        
        self.paths_tree.column("path", width=350, anchor=tk.W)
        self.paths_tree.column("pairs_found", width=100, anchor=tk.CENTER)
        self.paths_tree.column("target", width=100, anchor=tk.CENTER)
        self.paths_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        list_scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.paths_tree.yview)
        list_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.paths_tree.configure(yscrollcommand=list_scroll.set)
        
        self.paths_tree.bind("<<TreeviewSelect>>", self.on_path_select)

        # Buttons on the right
        btn_add_folder = self.create_button(sources_frame, "📁 Add Folder...", "#e5e5ea", self.fg_dark, self.add_folder_path)
        btn_add_folder.grid(row=0, column=1, sticky="ew", pady=2)

        btn_add_files = self.create_button(sources_frame, "📄 Add Files...", "#e5e5ea", self.fg_dark, self.add_file_paths)
        btn_add_files.grid(row=1, column=1, sticky="ew", pady=2)

        btn_remove = self.create_button(sources_frame, "❌ Remove Selected", "#e5e5ea", self.fg_dark, self.remove_selected_path)
        btn_remove.grid(row=2, column=1, sticky="ew", pady=2)

        btn_clear = self.create_button(sources_frame, "🧹 Clear All", "#e5e5ea", self.fg_dark, self.clear_source_paths)
        btn_clear.grid(row=3, column=1, sticky="ew", pady=2)

        # Configure Selected Path Edit Frame
        edit_frame = ttk.LabelFrame(sources_frame, text=" Configure Selected Path ", padding=10, style="Card.TLabelframe")
        edit_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        
        self.selected_path_lbl = ttk.Label(edit_frame, text="Selected: None", style="Card.TLabel", font=("Helvetica Neue", 10, "bold"))
        self.selected_path_lbl.pack(anchor=tk.W, pady=(0, 5))
        
        target_subframe = ttk.Frame(edit_frame, style="Card.TFrame")
        target_subframe.pack(fill=tk.X)
        
        ttk.Label(target_subframe, text="Target Count to Sample:", style="Card.TLabel").pack(side=tk.LEFT, padx=(0, 10))
        
        self.selected_path_target = tk.StringVar(value="10")
        self.target_entry = ttk.Entry(target_subframe, textvariable=self.selected_path_target, width=8)
        self.target_entry.pack(side=tk.LEFT, padx=(0, 10))
        
        # Bind change event on target entry
        self.selected_path_target.trace_add("write", self.on_target_change)

        sources_frame.columnconfigure(0, weight=1)
        sources_frame.columnconfigure(1, minsize=140)

        # 3. Destination Directory Card Frame
        dest_frame = ttk.LabelFrame(main_frame, text=" 2. Destination Folder ", padding=15, style="Card.TLabelframe")
        dest_frame.pack(fill=tk.X, pady=10)

        dest_lbl = ttk.Label(dest_frame, text="Destination Folder:", style="Card.TLabel")
        dest_lbl.grid(row=0, column=0, sticky=tk.W, pady=5)

        dest_entry = ttk.Entry(dest_frame, textvariable=self.dest_dir, width=60)
        dest_entry.grid(row=0, column=1, padx=(10, 10), pady=5, sticky="ew")

        dest_btn = self.create_button(dest_frame, "Browse...", "#e5e5ea", self.fg_dark, self.browse_dest)
        dest_btn.grid(row=0, column=2, pady=5)

        dest_frame.columnconfigure(1, weight=1)

        # 4. Scanning & Selection Settings Card Frame
        scan_select_frame = ttk.LabelFrame(main_frame, text=" 3. Selection & Scan Settings ", padding=15, style="Card.TLabelframe")
        scan_select_frame.pack(fill=tk.X, pady=10)

        # Checkbox Row
        options_subframe = ttk.Frame(scan_select_frame, style="Card.TFrame")
        options_subframe.grid(row=0, column=0, columnspan=3, sticky=tk.W, pady=(0, 10))

        recursive_chk = ttk.Checkbutton(options_subframe, text="Recursive Scan (Walk Subfolders)", variable=self.recursive_scan, style="TCheckbutton")
        recursive_chk.pack(side=tk.LEFT, padx=(0, 20))

        self.stats_lbl = ttk.Label(options_subframe, text="Status: No active scan.", style="Card.TLabel", font=("Helvetica Neue", 10, "italic"))
        self.stats_lbl.pack(side=tk.LEFT)

        # Action Button to Scan & Select
        self.scan_select_btn = self.create_button(scan_select_frame, "🔍 Scan & Select Random Pairs", self.accent_blue, "#ffffff", self.scan_and_select_pairs)
        self.scan_select_btn.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(5, 0))

        scan_select_frame.columnconfigure(1, weight=1)

        # 5. Selected Preview Card Frame
        preview_frame = ttk.LabelFrame(main_frame, text=" 4. Preview Selected Pairs ", padding=15, style="Card.TLabelframe")
        preview_frame.pack(fill=tk.X, pady=10)

        # Table showing selected files
        columns = ("base_name", "txt_file", "wav_file", "source_dir")
        self.tree = ttk.Treeview(preview_frame, columns=columns, show="headings", height=6)
        
        self.tree.heading("base_name", text="Base Key / Audio ID")
        self.tree.heading("txt_file", text="Text Selection Tables")
        self.tree.heading("wav_file", text="WAV Audio Files")
        self.tree.heading("source_dir", text="Relative Source Location")
        
        self.tree.column("base_name", width=250, anchor=tk.W)
        self.tree.column("txt_file", width=220, anchor=tk.W)
        self.tree.column("wav_file", width=180, anchor=tk.W)
        self.tree.column("source_dir", width=150, anchor=tk.W)

        self.tree.grid(row=0, column=0, sticky="nsew")

        tree_scroll = ttk.Scrollbar(preview_frame, orient="vertical", command=self.tree.yview)
        tree_scroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=tree_scroll.set)

        preview_frame.rowconfigure(0, weight=1)
        preview_frame.columnconfigure(0, weight=1)

        # 6. Relocation & Conflict Settings Card Frame
        reloc_frame = ttk.LabelFrame(main_frame, text=" 5. Relocation Settings ", padding=15, style="Card.TLabelframe")
        reloc_frame.pack(fill=tk.X, pady=10)

        # Operation Type Row
        op_lbl = ttk.Label(reloc_frame, text="File Operation:", style="Card.TLabel")
        op_lbl.grid(row=0, column=0, sticky=tk.W, pady=5)

        op_opt_frame = ttk.Frame(reloc_frame, style="Card.TFrame")
        op_opt_frame.grid(row=0, column=1, columnspan=2, sticky=tk.W, padx=10, pady=5)

        move_radio = ttk.Radiobutton(op_opt_frame, text="Move Files", variable=self.operation_type, value="move", style="TRadiobutton")
        move_radio.pack(side=tk.LEFT, padx=(0, 20))

        copy_radio = ttk.Radiobutton(op_opt_frame, text="Copy Files (Default)", variable=self.operation_type, value="copy", style="TRadiobutton")
        copy_radio.pack(side=tk.LEFT)

        # Flatten Structure Row
        flat_lbl = ttk.Label(reloc_frame, text="Folder Structure:", style="Card.TLabel")
        flat_lbl.grid(row=1, column=0, sticky=tk.W, pady=5)

        flat_opt_frame = ttk.Frame(reloc_frame, style="Card.TFrame")
        flat_opt_frame.grid(row=1, column=1, columnspan=2, sticky=tk.W, padx=10, pady=5)

        flat_yes = ttk.Radiobutton(flat_opt_frame, text="Flatten into Destination Folder", variable=self.flatten_structure, value=True, style="TRadiobutton")
        flat_yes.pack(side=tk.LEFT, padx=(0, 20))

        flat_no = ttk.Radiobutton(flat_opt_frame, text="Preserve Source Folder Structure (Default)", variable=self.flatten_structure, value=False, style="TRadiobutton")
        flat_no.pack(side=tk.LEFT)

        # Conflict Policy Row
        conflict_lbl = ttk.Label(reloc_frame, text="Naming Conflicts:", style="Card.TLabel")
        conflict_lbl.grid(row=2, column=0, sticky=tk.W, pady=5)

        conflict_opt_frame = ttk.Frame(reloc_frame, style="Card.TFrame")
        conflict_opt_frame.grid(row=2, column=1, columnspan=2, sticky=tk.W, padx=10, pady=5)

        conflict_rename = ttk.Radiobutton(conflict_opt_frame, text="Auto-Rename Collisions", variable=self.conflict_policy, value="rename", style="TRadiobutton")
        conflict_rename.pack(side=tk.LEFT, padx=(0, 20))

        conflict_overwrite = ttk.Radiobutton(conflict_opt_frame, text="Overwrite Existing Files", variable=self.conflict_policy, value="overwrite", style="TRadiobutton")
        conflict_overwrite.pack(side=tk.LEFT, padx=(0, 20))

        conflict_skip = ttk.Radiobutton(conflict_opt_frame, text="Skip Existing Files", variable=self.conflict_policy, value="skip", style="TRadiobutton")
        conflict_skip.pack(side=tk.LEFT)

        reloc_frame.columnconfigure(1, weight=1)

        # 2. Lower pane: Log View & Execute Button
        bottom_container = ttk.Frame(paned_window)
        paned_window.add(bottom_container, weight=1)

        log_frame = ttk.LabelFrame(bottom_container, text=" Execution Log ", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        # Text display for log
        self.log_text = scrolledtext.ScrolledText(
            log_frame, 
            height=8, 
            bg="#1e1e1e", 
            fg="#f8f8f2", 
            insertbackground="#ffffff", 
            font=("Courier New", 10),
            borderwidth=1,
            relief="solid"
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=(0, 5))
        self.log_text.configure(state=tk.DISABLED)

        # Progress elements
        progress_frame = ttk.Frame(log_frame, style="TFrame")
        progress_frame.pack(fill=tk.X, pady=(5, 5))

        self.progress_bar = ttk.Progressbar(progress_frame, orient="horizontal", mode="determinate")
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        self.progress_lbl = ttk.Label(progress_frame, text="Ready", font=("Helvetica Neue", 9, "bold"))
        self.progress_lbl.pack(side=tk.RIGHT)

        # Big run button
        self.run_btn = self.create_button(
            log_frame, 
            "🚀 Run File Relocation Operation", 
            self.accent_green, 
            "#ffffff", 
            self.execute_relocation,
            padding_y=10
        )
        self.run_btn.pack(fill=tk.X, pady=(5, 0))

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
        if hex_color == "#e5e5ea":
            return "#d1d1d6"  # Darker gray
        elif hex_color == self.accent_blue:
            return "#0056b3"  # Darker blue
        elif hex_color == self.accent_green:
            return "#248a3d"  # Darker green
        return hex_color

    def log_message(self, message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        formatted = f"[{timestamp}] {message}\n"
        
        # Write to ScrolledText
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, formatted)
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    # Path Treeview Selection Handlers
    def on_path_select(self, event):
        selected = self.paths_tree.selection()
        if not selected:
            self.selected_path_lbl.configure(text="Selected: None")
            return
        item_id = selected[0]
        item = self.source_paths_dict[item_id]
        
        name = os.path.basename(item['path'])
        if not name:
            name = item['path']
            
        self.selected_path_lbl.configure(text=f"Selected: {name} ({item['path']})")
        
        # Temporarily remove trace to avoid recursion
        self.selected_path_target.trace_info() # clear trace
        self.selected_path_target.set(str(item['target']))
        
    def on_target_change(self, *args):
        selected = self.paths_tree.selection()
        if not selected:
            return
        item_id = selected[0]
        val_str = self.selected_path_target.get().strip()
        if not val_str:
            return
        try:
            val = int(val_str)
            if val < 0:
                val = 0
            self.source_paths_dict[item_id]['target'] = val
            self.paths_tree.set(item_id, column="target", value=str(val))
        except ValueError:
            pass

    # Source Paths Controls
    def add_folder_path(self):
        folder = filedialog.askdirectory(title="Add Source Folder")
        if folder:
            folder_abs = os.path.abspath(folder)
            if folder_abs not in [os.path.abspath(p['path']) for p in self.source_paths_dict.values()]:
                item_id = str(self.path_id_counter)
                self.path_id_counter += 1
                
                self.source_paths_dict[item_id] = {
                    'path': folder,
                    'type': 'folder',
                    'target': 300, # default user target count
                    'pairs_found': 0,
                    'groups': []
                }
                
                self.paths_tree.insert("", tk.END, iid=item_id, values=(folder, "0", "300"))
                self.paths_tree.selection_set(item_id)
                self.log_message(f"Added source folder: '{folder}'")
            else:
                messagebox.showinfo("Duplicate Path", "This folder path is already in the list.")

    def add_file_paths(self):
        files = filedialog.askopenfilenames(
            title="Select WAV or TXT Files",
            filetypes=[("Audio/Text Files", "*.wav *.txt"), ("All Files", "*.*")]
        )
        if files:
            added = 0
            last_id = None
            for f in files:
                f_abs = os.path.abspath(f)
                if f_abs not in [os.path.abspath(p['path']) for p in self.source_paths_dict.values()]:
                    item_id = str(self.path_id_counter)
                    self.path_id_counter += 1
                    
                    self.source_paths_dict[item_id] = {
                        'path': f,
                        'type': 'file',
                        'target': 1, # single file target
                        'pairs_found': 0,
                        'groups': []
                    }
                    self.paths_tree.insert("", tk.END, iid=item_id, values=(f, "0", "1"))
                    last_id = item_id
                    added += 1
            if added > 0:
                self.log_message(f"Added {added} file path(s).")
                self.paths_tree.selection_set(last_id)
            else:
                messagebox.showinfo("Duplicate Path(s)", "All selected file paths are already in the list.")

    def remove_selected_path(self):
        selected = self.paths_tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Please select a path from the list to remove.")
            return
        
        for item_id in selected:
            removed = self.source_paths_dict.pop(item_id)
            self.paths_tree.delete(item_id)
            self.log_message(f"Removed source path: '{removed['path']}'")
        self.selected_path_lbl.configure(text="Selected: None")

    def clear_source_paths(self):
        if not self.source_paths_dict:
            return
        self.source_paths_dict.clear()
        for item in self.paths_tree.get_children():
            self.paths_tree.delete(item)
        self.log_message("Cleared all source paths.")
        self.selected_path_lbl.configure(text="Selected: None")

    def browse_dest(self):
        folder = filedialog.askdirectory(title="Select Destination Folder")
        if folder:
            self.dest_dir.set(folder)
            self.log_message(f"Destination folder set to: '{folder}'")

    # Core File Scanning & Pairing Logic
    def scan_path_for_groups(self, path):
        txt_files = []
        wav_files = []
        
        if os.path.isfile(path):
            lower_name = path.lower()
            if lower_name.endswith(".txt"):
                txt_files.append(path)
            elif lower_name.endswith(".wav"):
                wav_files.append(path)
        elif os.path.isdir(path):
            try:
                if self.recursive_scan.get():
                    for root_dir, _, files in os.walk(path):
                        for file in files:
                            lower_name = file.lower()
                            full_path = os.path.join(root_dir, file)
                            if lower_name.endswith(".txt"):
                                txt_files.append(full_path)
                            elif lower_name.endswith(".wav"):
                                wav_files.append(full_path)
                else:
                    for file in os.listdir(path):
                        lower_name = file.lower()
                        full_path = os.path.join(path, file)
                        if os.path.isfile(full_path):
                            if lower_name.endswith(".txt"):
                                txt_files.append(full_path)
                            elif lower_name.endswith(".wav"):
                                wav_files.append(full_path)
            except Exception as e:
                self.log_message(f"Error scanning folder '{path}': {e}")

        # De-duplicate lists
        txt_files = sorted(list(set(txt_files)))
        wav_files = sorted(list(set(wav_files)))

        # Grouping by base name (case-insensitive)
        groups = {} # base_lower -> {'txt': [paths], 'wav': [paths], 'base_display': str}

        def get_base_key(file_path):
            filename = os.path.basename(file_path)
            base = filename[:-4]
            # Strip standard table/selection patterns
            for keyword in [".table.", ".selections"]:
                if keyword in base.lower():
                    idx = base.lower().find(keyword)
                    base = base[:idx]
                    break
            return base

        for txt in txt_files:
            base = get_base_key(txt)
            base_lower = base.lower()
            if base_lower not in groups:
                groups[base_lower] = {'txt': [], 'wav': [], 'base_display': base}
            groups[base_lower]['txt'].append(txt)

        for wav in wav_files:
            base = get_base_key(wav)
            base_lower = base.lower()
            if base_lower not in groups:
                groups[base_lower] = {'txt': [], 'wav': [], 'base_display': base}
            groups[base_lower]['wav'].append(wav)

        # Build list of COMPLETE groups (having at least 1 txt and 1 wav)
        complete_groups = []
        for base_lower, contents in groups.items():
            has_txt = len(contents['txt']) > 0
            has_wav = len(contents['wav']) > 0
            if has_txt and has_wav:
                complete_groups.append({
                    'base_name': contents['base_display'],
                    'txt_files': contents['txt'],
                    'wav_files': contents['wav']
                })
        return complete_groups

    def scan_all_paths(self):
        total_groups_found = 0
        for item_id, info in self.source_paths_dict.items():
            path = info['path']
            self.log_message(f"Scanning: '{path}'")
            groups = self.scan_path_for_groups(path)
            
            info['groups'] = groups
            info['pairs_found'] = len(groups)
            
            self.paths_tree.set(item_id, column="pairs_found", value=str(len(groups)))
            total_groups_found += len(groups)
            
        return total_groups_found

    def scan_and_select_pairs(self):
        # 1. Check if source paths have been selected
        if not self.source_paths_dict:
            messagebox.showerror("Error", "Please add at least one source folder or file path first.")
            return

        # Clear tree preview and log
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.selected_groups.clear()

        # 2. Perform the scan
        self.log_message("Starting folder/file scan...")
        total_found = self.scan_all_paths()

        if total_found == 0:
            self.stats_lbl.configure(text="Status: Scan finished. 0 groups found.")
            messagebox.showinfo("No Groups Found", "No matching pairs of .wav and .txt files were found in the selected source paths.")
            return

        # 3. Perform random sampling per source path
        total_sampled = 0
        for item_id, info in self.source_paths_dict.items():
            path = info['path']
            groups = info.get('groups', [])
            target = info['target']
            
            if not groups:
                self.log_message(f"Skipping '{os.path.basename(path)}' - 0 complete pairs found.")
                continue
            
            k = min(target, len(groups))
            if k <= 0:
                self.log_message(f"Skipping '{os.path.basename(path)}' - Target count set to 0.")
                continue
                
            sampled = random.sample(groups, k)
            # Add metadata about which source path it belongs to for relative structure tracking
            for s in sampled:
                s['associated_source_path'] = path
                
            self.selected_groups.extend(sampled)
            total_sampled += k
            self.log_message(f"Sampled {k} pair(s) from '{os.path.basename(path)}' (found {len(groups)}, target {target})")

        # Sort them by base name for clean listing
        self.selected_groups.sort(key=lambda g: g['base_name'].lower())

        # 4. Populate tree view preview
        for i, group in enumerate(self.selected_groups):
            txt_names = ", ".join([os.path.basename(f) for f in group['txt_files']])
            wav_names = ", ".join([os.path.basename(f) for f in group['wav_files']])
            
            # Show location relative to the parent of the associated source path (to preserve GIB, Neg, etc.)
            rel_loc = self.get_relative_path_for_group(group)
            
            self.tree.insert(
                "", 
                tk.END, 
                iid=str(i), 
                values=(group['base_name'], txt_names, wav_names, rel_loc)
            )

        status_text = f"Status: Scanned paths. Selected {total_sampled} groups in total."
        self.stats_lbl.configure(text=status_text)
        self.log_message(f"Sampling complete. Selected {total_sampled} group(s) of files. Preview loaded below.")

    def get_relative_path_for_group(self, group):
        # Find path parent directory relative to its associated source path
        first_file = group['txt_files'][0]
        first_file_abs = os.path.abspath(first_file)
        
        sp = group.get('associated_source_path')
        if not sp:
            return "."
            
        sp_abs = os.path.abspath(sp)
        if os.path.isdir(sp_abs):
            parent_of_sp = os.path.dirname(sp_abs)
            if os.path.commonpath([parent_of_sp, first_file_abs]) == parent_of_sp:
                rel_path = os.path.relpath(first_file_abs, parent_of_sp)
                return os.path.dirname(rel_path)
        return "."

    # Execute Move/Copy Operations
    def execute_relocation(self):
        # 1. Validate inputs
        if not self.selected_groups:
            messagebox.showerror("Error", "No pairs selected. Please run 'Scan & Select Random Pairs' first.")
            return

        dest = self.dest_dir.get().strip()
        if not dest:
            messagebox.showerror("Error", "Please select a destination folder.")
            return

        # 2. Check/create destination
        if not os.path.exists(dest):
            if messagebox.askyesno("Create Folder?", f"Destination folder does not exist:\n{dest}\n\nDo you want to create it?"):
                try:
                    os.makedirs(dest, exist_ok=True)
                    self.log_message(f"Created destination directory: '{dest}'")
                except Exception as e:
                    self.log_message(f"Error creating destination folder: {e}")
                    messagebox.showerror("Error", f"Failed to create destination folder:\n{e}")
                    return
            else:
                self.log_message("Operation cancelled (destination does not exist).")
                return

        dest_abs = os.path.abspath(dest)
        
        op = self.operation_type.get()
        confirm_msg = f"Are you sure you want to {op} the {len(self.selected_groups)} selected file groups to:\n{dest}?"
        if not messagebox.askyesno(f"Confirm File {op.capitalize()}", confirm_msg):
            self.log_message("Operation cancelled by user.")
            return

        self.log_message(f"Starting file {op} operation...")
        
        # Calculate total files to relocate
        total_files = sum(len(g['txt_files']) + len(g['wav_files']) for g in self.selected_groups)
        self.progress_bar.configure(maximum=total_files, value=0)
        
        processed_files = 0
        success_count = 0
        error_count = 0
        skipped_count = 0
        
        flatten = self.flatten_structure.get()
        policy = self.conflict_policy.get()

        for idx, group in enumerate(self.selected_groups):
            self.progress_lbl.configure(text=f"Group {idx+1}/{len(self.selected_groups)}")
            self.root.update_idletasks()

            # Gather all files in this group
            files_to_process = []
            for tf in group['txt_files']:
                files_to_process.append(('txt', tf))
            for wf in group['wav_files']:
                files_to_process.append(('wav', wf))

            group_all_ok = True
            
            for ftype, src_path in files_to_process:
                processed_files += 1
                self.progress_bar.configure(value=processed_files)
                self.root.update_idletasks()

                if not os.path.exists(src_path):
                    self.log_message(f"❌ Error: File not found at source: '{src_path}'")
                    error_count += 1
                    group_all_ok = False
                    continue

                filename = os.path.basename(src_path)
                
                # Determine subpath structure
                if flatten:
                    target_dir = dest_abs
                else:
                    rel_dir = self.get_relative_path_for_file(src_path, group.get('associated_source_path'))
                    target_dir = os.path.join(dest_abs, rel_dir)

                target_path = os.path.join(target_dir, filename)

                # Naming conflict resolution
                if os.path.exists(target_path):
                    if policy == "skip":
                        self.log_message(f"⏭️ Skipped existing file: '{filename}'")
                        skipped_count += 1
                        continue
                    elif policy == "rename":
                        base_name, ext = os.path.splitext(filename)
                        counter = 1
                        while os.path.exists(os.path.join(target_dir, f"{base_name}_{counter}{ext}")):
                            counter += 1
                        filename = f"{base_name}_{counter}{ext}"
                        target_path = os.path.join(target_dir, filename)
                        self.log_message(f"🔄 Name collision: renamed to '{filename}'")
                    elif policy == "overwrite":
                        self.log_message(f"🗑️ Overwriting existing file: '{filename}'")
                        try:
                            if os.path.isdir(target_path):
                                shutil.rmtree(target_path)
                            else:
                                os.remove(target_path)
                        except Exception as e:
                            self.log_message(f"⚠️ Warning: Could not delete existing file '{filename}': {e}")

                # Create output folder
                try:
                    os.makedirs(os.path.dirname(target_path), exist_ok=True)
                except Exception as e:
                    self.log_message(f"❌ Error creating directory '{os.path.dirname(target_path)}': {e}")
                    error_count += 1
                    group_all_ok = False
                    continue

                # Execute action
                try:
                    if op == "move":
                        shutil.move(src_path, target_path)
                        action_verb = "Moved"
                    else:
                        shutil.copy2(src_path, target_path)
                        action_verb = "Copied"
                        
                    self.log_message(f"✅ {action_verb}: '{os.path.basename(src_path)}' -> '{os.path.relpath(target_path, dest_abs)}'")
                    success_count += 1
                except Exception as e:
                    self.log_message(f"❌ Error during {op} of '{os.path.basename(src_path)}': {e}")
                    error_count += 1
                    group_all_ok = False

            # Update status in tree view for this group
            item_status = "Success" if group_all_ok else "Failed/Warning"
            if error_count > 0 and success_count == 0:
                item_status = "Failed"
            self.tree.set(str(idx), column="source_dir", value=f"{self.tree.set(str(idx), 'source_dir')} ({item_status})")

        # Finished summary
        self.progress_lbl.configure(text="Finished")
        summary_msg = f"Relocation finished: {success_count} file(s) processed successfully. {error_count} error(s). {skipped_count} skipped."
        self.log_message(summary_msg)
        
        if error_count == 0 and success_count > 0:
            self.run_btn.configure(bg=self.accent_green)
            self.root.after(3000, lambda: self.run_btn.configure(bg=self.accent_green))
            messagebox.showinfo("Operation Complete", f"Success! {success_count} file(s) relocated cleanly.")
        else:
            messagebox.showwarning("Operation Finished", f"Relocation completed with issues:\n{summary_msg}")

        # Clear active selection pool to prevent running again on same items
        self.selected_groups.clear()

    def get_relative_path_for_file(self, file_path, source_path):
        if not source_path:
            return ""
        file_path_abs = os.path.abspath(file_path)
        sp_abs = os.path.abspath(source_path)
        if os.path.isdir(sp_abs):
            parent_of_sp = os.path.dirname(sp_abs)
            if os.path.commonpath([parent_of_sp, file_path_abs]) == parent_of_sp:
                rel_path = os.path.relpath(file_path_abs, parent_of_sp)
                return os.path.dirname(rel_path)
        return ""

def main():
    root = tk.Tk()
    app = RandomPairMoverApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
