#!/usr/bin/env python3
"""
Primate Audio & Annotation Duplicate Viewer
Recursively finds duplicate .wav and .txt files, groups them by name,
and allows visual comparison via spectrograms (for .wav) and text view (for .txt).
"""

import os
import sys
import time
from datetime import datetime
from collections import defaultdict
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import tkinter.scrolledtext as scrolledtext

# Optional dependencies for Spectrogram Plotting
try:
    import numpy as np
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


class DuplicateViewerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🔍 Primate Audio & Annotation Duplicate Viewer")
        self.root.geometry("1300x820")
        
        # Check platform for cursor setting
        self.is_mac = self.root.tk.call("tk", "windowingsystem") == "aqua"
        self.cursor_type = "pointinghand" if self.is_mac else "hand2"

        # --- Premium Light Mode Palette ---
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
        self.accent_red_hover = "#dc3545"
        self.border_color = "#d1d1d6"     # Card border (light grey)
        
        self.root.configure(bg=self.bg_main)

        # --- App State Variables ---
        self.target_dir = tk.StringVar(value=os.path.dirname(os.path.abspath(__file__)))
        self.wav_duplicates = {}          # filename -> list of paths
        self.txt_duplicates = {}          # filename -> list of paths
        self.combined_duplicates = {}     # base_prefix -> list of paths (contains both wav and txt)
        self.selected_filename = None     # Current selected duplicate filename
        self.selected_file_type = None    # "wav", "txt" or "combined"
        self.selected_paths = []          # List of paths for the selected duplicate
        self.current_preview_path = None  # Active preview path
        self.play_process = None          # subprocess.Popen for afplay

        # Set Custom Styling
        self.setup_styles()

        # Build Layout
        self.create_layout()

        # Handle window closure to clean up play processes
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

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

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        # Configure base styles
        style.configure(".", background=self.bg_main, foreground=self.fg_dark)
        style.configure("TFrame", background=self.bg_main)
        style.configure("Card.TFrame", background=self.bg_card, borderwidth=1, relief="solid", bordercolor=self.border_color, lightcolor=self.border_color, darkcolor=self.border_color)
        style.configure("InnerCard.TFrame", background=self.bg_card_inner)
        
        # Configure labels
        style.configure("TLabel", background=self.bg_main, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        style.configure("Card.TLabel", background=self.bg_card, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        style.configure("InnerCard.TLabel", background=self.bg_card_inner, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        
        style.configure("Header.TLabel", background=self.bg_card, font=("Helvetica Neue", 13, "bold"), foreground=self.fg_dark)
        style.configure("Title.TLabel", background=self.bg_main, font=("Helvetica Neue", 18, "bold"), foreground=self.fg_dark)
        style.configure("Subtitle.TLabel", background=self.bg_main, font=("Helvetica Neue", 10), foreground=self.fg_muted)
        
        # Configure entries
        style.configure("TEntry", fieldbackground=self.bg_card_inner, foreground=self.fg_dark, insertcolor=self.fg_dark, font=("Helvetica Neue", 10))
        
        # Treeview styling (Crucial for light mode look)
        style.configure("Treeview", 
                        background=self.bg_card, 
                        fieldbackground=self.bg_card, 
                        foreground=self.fg_dark, 
                        borderwidth=0, 
                        rowheight=26,
                        font=("Helvetica Neue", 10))
        style.configure("Treeview.Heading", 
                        background=self.bg_card_inner, 
                        foreground=self.fg_dark, 
                        relief="flat", 
                        font=("Helvetica Neue", 10, "bold"))
        style.map("Treeview", 
                  background=[("selected", self.accent_blue)], 
                  foreground=[("selected", "#ffffff")])
        style.map("Treeview.Heading", 
                  background=[("active", self.bg_hover)])

        # Scrollbar styles
        style.configure("TScrollbar", arrowcolor=self.fg_muted, bordercolor=self.border_color, troughcolor=self.bg_main)

    def create_layout(self):
        # 1. Header Area
        header_frame = ttk.Frame(self.root, padding=(20, 15, 20, 5))
        header_frame.pack(fill=tk.X)
        
        title_lbl = ttk.Label(header_frame, text="🔍 Primate Audio & Annotation Duplicate Viewer", style="Title.TLabel")
        title_lbl.pack(anchor=tk.W)
        
        subtitle_lbl = ttk.Label(header_frame, text="Recursively scan folders for duplicate WAV and TXT files, inspect properties, and view content or spectrograms side-by-side.", style="Subtitle.TLabel")
        subtitle_lbl.pack(anchor=tk.W, pady=(2, 0))

        # 2. Main PanedWindow (Split Left / Right)
        self.main_pane = ttk.Panedwindow(self.root, orient=tk.HORIZONTAL)
        self.main_pane.pack(fill=tk.BOTH, expand=True, padx=20, pady=(5, 10))

        # --- LEFT SIDEBAR (Folder Scan & Duplicate Tree & Location Tree) ---
        left_sidebar = ttk.Frame(self.main_pane)
        self.main_pane.add(left_sidebar, weight=3)

        # Card 1: Directory Selection & Scan Button
        scan_card = ttk.Frame(left_sidebar, padding=12)
        scan_card.pack(fill=tk.X, pady=(0, 10))
        self.draw_card_border(scan_card)
        scan_card.configure(style="Card.TFrame")

        ttk.Label(scan_card, text="📂 Target Folder Directory", font=("Helvetica Neue", 11, "bold"), background=self.bg_card).pack(anchor=tk.W, pady=(0, 6))
        
        dir_select_frame = ttk.Frame(scan_card, style="Card.TFrame")
        dir_select_frame.pack(fill=tk.X)
        
        self.dir_entry = ttk.Entry(dir_select_frame, textvariable=self.target_dir)
        self.dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        
        browse_btn = self.create_custom_button(dir_select_frame, "Browse...", self.accent_blue, "white", self.browse_folder, font=("Helvetica Neue", 9, "bold"), padx=10)
        browse_btn.pack(side=tk.LEFT, padx=(0, 6))

        # Grouping Mode selection
        group_mode_frame = ttk.Frame(scan_card, style="Card.TFrame")
        group_mode_frame.pack(fill=tk.X, pady=(6, 0))
        
        ttk.Label(group_mode_frame, text="🔍 Group Mode:", font=("Helvetica Neue", 9, "bold"), background=self.bg_card).pack(side=tk.LEFT, padx=(0, 6))
        
        self.grouping_mode = tk.StringVar(value="Base Name Prefix (Combined)")
        self.group_combo = ttk.Combobox(group_mode_frame, textvariable=self.grouping_mode, state="readonly", font=("Helvetica Neue", 9))
        self.group_combo["values"] = ("Base Name Prefix (Combined)", "Exact Filename (Separated)")
        self.group_combo.pack(side=tk.LEFT, fill=tk.X, expand=True)

        scan_btn = self.create_custom_button(scan_card, "⚡ Scan For Duplicates", self.accent_green, "white", self.start_scan, font=("Helvetica Neue", 10, "bold"), pady=6)
        scan_btn.pack(fill=tk.X, pady=(8, 0))

        # Card 2: Duplicate Files Tree List
        tree_card = ttk.Frame(left_sidebar, padding=12)
        tree_card.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.draw_card_border(tree_card)
        tree_card.configure(style="Card.TFrame")

        ttk.Label(tree_card, text="📋 Found Duplicate Filenames", font=("Helvetica Neue", 11, "bold"), background=self.bg_card).pack(anchor=tk.W, pady=(0, 6))
        
        # Duplicate list tree view
        tree_frame = ttk.Frame(tree_card, style="Card.TFrame")
        tree_frame.pack(fill=tk.BOTH, expand=True)

        self.duplicate_tree = ttk.Treeview(tree_frame, columns=("count",), selectmode="browse", show="tree")
        self.duplicate_tree.heading("#0", text="Filename")
        self.duplicate_tree.column("#0", minwidth=200, width=280)
        self.duplicate_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        tree_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.duplicate_tree.yview)
        self.duplicate_tree.configure(yscrollcommand=tree_scroll.set)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.duplicate_tree.bind("<<TreeviewSelect>>", self.on_duplicate_selected)

        # Card 3: Duplicate Locations List
        loc_card = ttk.Frame(left_sidebar, padding=12)
        loc_card.pack(fill=tk.X, pady=(0, 0))
        loc_card.configure(height=225, style="Card.TFrame")
        loc_card.pack_propagate(False)
        self.draw_card_border(loc_card)

        ttk.Label(loc_card, text="📍 Duplicate File Locations", font=("Helvetica Neue", 11, "bold"), background=self.bg_card).pack(anchor=tk.W, pady=(0, 6))
        
        loc_frame = ttk.Frame(loc_card, style="Card.TFrame")
        loc_frame.pack(fill=tk.BOTH, expand=True)
        
        # Paths treeview with details columns: Size and Date Modified
        self.paths_tree = ttk.Treeview(loc_frame, columns=("size", "modified"), selectmode="browse", show="headings")
        self.paths_tree.heading("size", text="Size")
        self.paths_tree.column("size", width=70, anchor=tk.CENTER)
        self.paths_tree.heading("modified", text="Date Modified")
        self.paths_tree.column("modified", width=130, anchor=tk.CENTER)
        
        # We use a custom display layout where #0 is empty and we pack/configure paths_tree
        self.paths_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # We'll put path string as a separate column or just let it horizontal scroll or fit. Let's make columns: Path, Size, Modified
        self.paths_tree.configure(columns=("path", "size", "modified"))
        self.paths_tree.heading("path", text="Absolute Path")
        self.paths_tree.column("path", minwidth=150, width=220, anchor=tk.W)
        self.paths_tree.heading("size", text="Size")
        self.paths_tree.column("size", width=70, anchor=tk.CENTER)
        self.paths_tree.heading("modified", text="Modified")
        self.paths_tree.column("modified", width=120, anchor=tk.CENTER)
        
        loc_scroll = ttk.Scrollbar(loc_frame, orient="vertical", command=self.paths_tree.yview)
        self.paths_tree.configure(yscrollcommand=loc_scroll.set)
        loc_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.paths_tree.bind("<<TreeviewSelect>>", self.on_path_selected)

        loc_btn_frame = ttk.Frame(loc_card, style="Card.TFrame")
        loc_btn_frame.pack(fill=tk.X, pady=(6, 0))
        
        self.btn_delete_copy = self.create_custom_button(
            loc_btn_frame, "🗑 Delete Selected Copy", "#ffcdd2", "black", 
            self.delete_selected_copy, font=("Helvetica Neue", 9, "bold"), pady=4
        )
        self.btn_delete_copy.pack(fill=tk.X)

        # --- RIGHT PREVIEW/VIEWER AREA ---
        self.right_viewer = ttk.Frame(self.main_pane)
        self.main_pane.add(self.right_viewer, weight=7)

        # Container for Viewer card
        self.viewer_card = ttk.Frame(self.right_viewer, padding=15, style="Card.TFrame")
        self.viewer_card.pack(fill=tk.BOTH, expand=True)
        self.draw_card_border(self.viewer_card)

        # Top Header of Viewer Card
        self.viewer_header = ttk.Frame(self.viewer_card, style="Card.TFrame")
        self.viewer_header.pack(fill=tk.X, pady=(0, 10))

        self.lbl_viewer_title = ttk.Label(self.viewer_header, text="🔍 Document / Audio Previewer", style="Header.TLabel")
        self.lbl_viewer_title.pack(anchor=tk.W)
        self.lbl_viewer_filepath = ttk.Label(self.viewer_header, text="Select a duplicate file location from the list on the left to display its preview.", style="Subtitle.TLabel")
        self.lbl_viewer_filepath.pack(anchor=tk.W, pady=(2, 0))

        # Separator line
        sep = ttk.Separator(self.viewer_card, orient=tk.HORIZONTAL)
        sep.pack(fill=tk.X, pady=(0, 10))

        # Scrollable Content Panel for dynamic multiple file previews
        self.content_container = ttk.Frame(self.viewer_card, style="Card.TFrame")
        self.content_container.pack(fill=tk.BOTH, expand=True)

        self.viewer_canvas = tk.Canvas(self.content_container, bg=self.bg_card, highlightthickness=0)
        self.viewer_scrollbar = ttk.Scrollbar(self.content_container, orient="vertical", command=self.viewer_canvas.yview)
        self.viewer_canvas.configure(yscrollcommand=self.viewer_scrollbar.set)

        self.viewer_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.viewer_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.scrollable_frame = ttk.Frame(self.viewer_canvas, style="Card.TFrame")
        self.scrollable_frame_id = self.viewer_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")

        # Configure scrollable frame behavior
        self.scrollable_frame.bind("<Configure>", self.on_frame_configure)
        self.viewer_canvas.bind("<Configure>", self.on_canvas_configure)
        
        # Bind mousewheel to canvas scrolling
        self.viewer_canvas.bind_all("<MouseWheel>", self.on_mousewheel)

        # Active Matplotlib figures tracking list (to avoid memory leaks)
        self.active_figs = []

        # Initially show a nice placeholder inside the scrollable_frame
        self.lbl_placeholder = ttk.Label(self.scrollable_frame, 
                                         text="📂 Select a duplicate group or file location on the left sidebar\nto display spectrograms or annotation content.", 
                                         style="Subtitle.TLabel", font=("Helvetica Neue", 11), justify=tk.CENTER)
        self.lbl_placeholder.pack(pady=150, expand=True)

        # 3. Status Bar
        self.status_frame = ttk.Frame(self.root, padding=(20, 3, 20, 3))
        self.status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.status_lbl = ttk.Label(self.status_frame, text="Ready. Choose a directory to scan.", style="Subtitle.TLabel")
        self.status_lbl.pack(side=tk.LEFT)

    def draw_card_border(self, frame):
        frame.configure(borderwidth=1, relief="solid")

    def create_custom_button(self, parent, text, bg_color, fg_color, command, font=("Helvetica Neue", 10), padx=8, pady=4):
        btn = tk.Button(parent, text=text, bg=bg_color, fg=fg_color, activebackground=bg_color, activeforeground=fg_color,
                        relief="flat", bd=0, highlightthickness=0, font=font, cursor=self.cursor_type,
                        command=command, padx=padx, pady=pady)
        return btn

    def browse_folder(self):
        selected = filedialog.askdirectory(initialdir=self.target_dir.get(), title="Select Target Directory to Scan")
        if selected:
            self.target_dir.set(selected)

    def get_base_prefix(self, filename):
        import re
        base = filename
        if base.lower().endswith(".txt"):
            base = base[:-4]
        elif base.lower().endswith(".wav"):
            base = base[:-4]
            
        # Strip other suffixes if they exist
        suffixes = [".table.1.selections", ".table.2.selections", ".selections", ".table.1", ".table.2"]
        for suff in suffixes:
            if base.lower().endswith(suff):
                base = base[:-len(suff)]
                
        # Regex match up to Xs_Ys (e.g. 1894.0s_1897.0s)
        match = re.match(r"^(.*_\d+(?:\.\d+)?s_\d+(?:\.\d+)?s)", base)
        if match:
            return match.group(1)
        return base

    def start_scan(self):
        directory = self.target_dir.get()
        if not directory or not os.path.exists(directory):
            messagebox.showerror("Error", "Selected target directory does not exist.")
            return

        self.update_status("Scanning directory recursively...")
        self.root.update()

        total_scanned = 0
        group_mode = self.grouping_mode.get()

        try:
            if group_mode == "Base Name Prefix (Combined)":
                prefix_files = defaultdict(list)
                for root, dirs, files in os.walk(directory):
                    if "__pycache__" in root or ".git" in root:
                        continue
                    for fname in files:
                        total_scanned += 1
                        ext = os.path.splitext(fname)[1].lower()
                        if ext in (".wav", ".txt"):
                            full_path = os.path.join(root, fname)
                            prefix = self.get_base_prefix(fname)
                            prefix_files[prefix].append(full_path)

                # Filter: duplicate means prefix exists in more than 1 distinct parent directories,
                # or there are duplicates of WAV or TXT files.
                self.combined_duplicates = {}
                for prefix, paths in prefix_files.items():
                    wavs = [p for p in paths if p.lower().endswith(".wav")]
                    txts = [p for p in paths if p.lower().endswith(".txt")]
                    
                    if len(wavs) > 1 or len(txts) > 1:
                        self.combined_duplicates[prefix] = sorted(paths, key=lambda p: (os.path.splitext(p)[1], p))
                
                # Clear Trees
                for item in self.duplicate_tree.get_children():
                    self.duplicate_tree.delete(item)
                for item in self.paths_tree.get_children():
                    self.paths_tree.delete(item)

                self.selected_filename = None
                self.selected_file_type = None
                self.selected_paths = []
                self.current_preview_path = None
                self.stop_audio()
                self.show_placeholder("Select a duplicate base prefix on the left sidebar to preview.")

                # Populate combined tree
                combined_parent = self.duplicate_tree.insert("", "end", text=f"📁 Combined Groups ({len(self.combined_duplicates)})", open=True)
                for prefix, paths in sorted(self.combined_duplicates.items()):
                    self.duplicate_tree.insert(combined_parent, "end", iid=f"combined:{prefix}", text=f"{prefix} ({len(paths)} files)")

                self.update_status(f"Scan complete. Inspected {total_scanned} files. Found {len(self.combined_duplicates)} duplicate base prefix groups.")

            else:
                # Exact Filename (Separated)
                wav_files = defaultdict(list)
                txt_files = defaultdict(list)
                for root, dirs, files in os.walk(directory):
                    if "__pycache__" in root or ".git" in root:
                        continue
                    for fname in files:
                        total_scanned += 1
                        ext = os.path.splitext(fname)[1].lower()
                        full_path = os.path.join(root, fname)
                        if ext == ".wav":
                            wav_files[fname].append(full_path)
                        elif ext == ".txt":
                            txt_files[fname].append(full_path)

                self.wav_duplicates = {k: sorted(v) for k, v in wav_files.items() if len(v) > 1}
                self.txt_duplicates = {k: sorted(v) for k, v in txt_files.items() if len(v) > 1}

                # Clear Trees
                for item in self.duplicate_tree.get_children():
                    self.duplicate_tree.delete(item)
                for item in self.paths_tree.get_children():
                    self.paths_tree.delete(item)

                self.selected_filename = None
                self.selected_file_type = None
                self.selected_paths = []
                self.current_preview_path = None
                self.stop_audio()
                self.show_placeholder("Select a duplicate filename on the left sidebar to preview.")

                # Populate split trees
                wav_parent = self.duplicate_tree.insert("", "end", text=f"🔊 WAV Duplicates ({len(self.wav_duplicates)})", open=True)
                for fname, paths in sorted(self.wav_duplicates.items()):
                    self.duplicate_tree.insert(wav_parent, "end", iid=f"wav:{fname}", text=f"{fname} ({len(paths)} copies)")

                txt_parent = self.duplicate_tree.insert("", "end", text=f"📄 TXT Duplicates ({len(self.txt_duplicates)})", open=True)
                for fname, paths in sorted(self.txt_duplicates.items()):
                    self.duplicate_tree.insert(txt_parent, "end", iid=f"txt:{fname}", text=f"{fname} ({len(paths)} copies)")

                self.update_status(f"Scan complete. Inspected {total_scanned} files. Found {len(self.wav_duplicates)} duplicate WAV names, {len(self.txt_duplicates)} duplicate TXT names.")

        except Exception as e:
            messagebox.showerror("Scan Error", f"An error occurred while scanning: {e}")
            self.update_status("Scan aborted due to error.")

    def on_duplicate_selected(self, event):
        selected_items = self.duplicate_tree.selection()
        if not selected_items:
            return
            
        item_id = selected_items[0]
        
        # If clicked on header category nodes
        if not ":" in item_id:
            return

        # Clear path list
        for item in self.paths_tree.get_children():
            self.paths_tree.delete(item)

        self.stop_audio()

        file_type, fname = item_id.split(":", 1)
        self.selected_filename = fname
        self.selected_file_type = file_type
        
        if file_type == "wav":
            self.selected_paths = self.wav_duplicates.get(fname, [])
        elif file_type == "txt":
            self.selected_paths = self.txt_duplicates.get(fname, [])
        elif file_type == "combined":
            self.selected_paths = self.combined_duplicates.get(fname, [])

        # Display paths in Paths list tree
        for path in self.selected_paths:
            try:
                size_bytes = os.path.getsize(path)
                if size_bytes < 1024:
                    size_str = f"{size_bytes} B"
                elif size_bytes < 1024 * 1024:
                    size_str = f"{size_bytes / 1024:.1f} KB"
                else:
                    size_str = f"{size_bytes / (1024 * 1024):.1f} MB"

                mtime = os.path.getmtime(path)
                mtime_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
            except Exception:
                size_str = "Error"
                mtime_str = "Error"

            # Display relative path from target dir if possible, else absolute path
            rel_path = os.path.relpath(path, self.target_dir.get())
            self.paths_tree.insert("", "end", iid=path, values=(rel_path, size_str, mtime_str))

        # Preview every file in the group immediately!
        self.preview_paths(self.selected_paths)

    def on_path_selected(self, event):
        selected_items = self.paths_tree.selection()
        if not selected_items:
            return
            
        file_path = selected_items[0]
        self.current_preview_path = file_path
        self.stop_audio()

        # Update preview headers to highlight only this file
        self.lbl_viewer_title.configure(text=f"Previewing: {os.path.basename(file_path)}")
        self.lbl_viewer_filepath.configure(text=file_path)

        # Show only this single file on the right side!
        self.preview_paths([file_path])

    def on_frame_configure(self, event):
        self.viewer_canvas.configure(scrollregion=self.viewer_canvas.bbox("all"))

    def on_canvas_configure(self, event):
        canvas_width = event.width
        self.viewer_canvas.itemconfig(self.scrollable_frame_id, width=canvas_width)

    def on_mousewheel(self, event):
        if self.is_mac:
            self.viewer_canvas.yview_scroll(int(-1 * event.delta), "units")
        else:
            self.viewer_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def show_placeholder(self, message):
        self.stop_audio()
        # Clear existing cards in scrollable frame
        for child in self.scrollable_frame.winfo_children():
            child.destroy()
        # Close and clear active Matplotlib figures
        if hasattr(self, 'active_figs'):
            for fig in self.active_figs:
                try:
                    import matplotlib.pyplot as plt
                    plt.close(fig)
                except:
                    pass
        self.active_figs = []
        
        self.lbl_placeholder = ttk.Label(self.scrollable_frame, 
                                         text=message, 
                                         style="Subtitle.TLabel", font=("Helvetica Neue", 11), justify=tk.CENTER)
        self.lbl_placeholder.pack(pady=150, expand=True)
        self.viewer_canvas.yview_moveto(0)

    def get_annotations_formatted(self, txt_path):
        try:
            with open(txt_path, "r", errors="ignore") as f:
                lines = f.readlines()
            if not lines:
                return "Empty file."
            headers = lines[0].strip().split('\t')
            if "Annotation" in headers:
                ann_idx = headers.index("Annotation")
                sel_idx = headers.index("Selection") if "Selection" in headers else -1
                
                output_lines = []
                for line in lines[1:]:
                    if line.strip():
                        parts = line.strip().split('\t')
                        if len(parts) > ann_idx:
                            sel_val = parts[sel_idx] if (sel_idx >= 0 and len(parts) > sel_idx) else "?"
                            output_lines.append(f"Selection {sel_val}: {parts[ann_idx]}")
                return "\n".join(output_lines)
            else:
                return "".join(lines[:10]) + ("\n... [Truncated]" if len(lines) > 10 else "")
        except Exception as e:
            return f"Error reading text: {e}"

    def build_spectrogram_widget(self, parent, wav_path):
        fig = Figure(figsize=(6, 2.5), dpi=100, facecolor="#ffffff")
        ax = fig.add_subplot(111)
        ax.set_facecolor("#f5f5f7")
        
        # Configure axes
        ax.tick_params(colors="#1d1d1f", labelsize=8)
        ax.xaxis.label.set_color("#86868b")
        ax.yaxis.label.set_color("#86868b")
        for spine in ax.spines.values():
            spine.set_color("#d1d1d6")
            
        ax.set_title("Spectrogram", color="#1d1d1f", fontsize=10, fontweight="bold")
        ax.set_xlabel("Time (s)", fontsize=8)
        ax.set_ylabel("Frequency (Hz)", fontsize=8)
        
        try:
            import wave
            with wave.open(wav_path, 'rb') as wav_file:
                params = wav_file.getparams()
                nchannels, sampwidth, framerate, nframes = params[:4]
                str_data = wav_file.readframes(nframes)
                if sampwidth == 2:
                    dtype = np.int16
                elif sampwidth == 4:
                    dtype = np.int32
                elif sampwidth == 1:
                    dtype = np.uint8
                else:
                    dtype = np.int16
                    
                data = np.frombuffer(str_data, dtype=dtype)
                if nchannels > 1:
                    data = data[0::nchannels]
                    
            ax.specgram(data, NFFT=512, Fs=framerate, noverlap=256, cmap="viridis")
            ax.set_title(f"Spectrogram: {os.path.basename(wav_path)}", color="#1d1d1f", fontsize=10, fontweight="bold")
            
            if framerate > 8000:
                ax.set_ylim(0, min(8000, framerate / 2))
            else:
                ax.set_ylim(0, framerate / 2)
                
        except Exception as e:
            ax.text(0.5, 0.5, f"Error plotting: {str(e)[:40]}", 
                    color="#ff3b30", ha="center", va="center", transform=ax.transAxes)
            ax.set_title("Spectrogram Error", color="#ff3b30", fontsize=10, fontweight="bold")
            
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas_widget = canvas.get_tk_widget()
        canvas_widget.configure(bg="#ffffff", highlightthickness=0)
        canvas_widget.pack(fill=tk.BOTH, expand=True)
        canvas.draw()
        
        self.active_figs.append(fig)

    def preview_paths(self, paths):
        # Stop any active audio
        self.stop_audio()

        # Close and clear active Matplotlib figures to avoid memory leaks
        if hasattr(self, 'active_figs'):
            for fig in self.active_figs:
                try:
                    import matplotlib.pyplot as plt
                    plt.close(fig)
                except:
                    pass
        self.active_figs = []

        # Clear existing cards in scrollable frame
        for child in self.scrollable_frame.winfo_children():
            child.destroy()

        if not paths:
            lbl = ttk.Label(self.scrollable_frame, text="No preview available.", style="Subtitle.TLabel")
            lbl.pack(pady=40)
            return

        # Load each path
        for path in paths:
            if not os.path.exists(path):
                continue

            ext = os.path.splitext(path)[1].lower()
            
            # Create a card for this file
            card = ttk.Frame(self.scrollable_frame, padding=12, style="Card.TFrame")
            card.pack(fill=tk.X, expand=True, pady=(0, 12), padx=2)
            self.draw_card_border(card)

            # Title showing filename & relative path
            rel_dir = os.path.relpath(os.path.dirname(path), self.target_dir.get())
            if rel_dir == ".":
                rel_dir = "Target Root"
            
            fname = os.path.basename(path)
            
            try:
                size_bytes = os.path.getsize(path)
                if size_bytes < 1024:
                    size_str = f"{size_bytes} B"
                elif size_bytes < 1024 * 1024:
                    size_str = f"{size_bytes / 1024:.1f} KB"
                else:
                    size_str = f"{size_bytes / (1024 * 1024):.1f} MB"
                
                mtime = os.path.getmtime(path)
                mtime_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
            except:
                size_str = "Error"
                mtime_str = "Error"

            header_text = f"{'🔊 WAV' if ext == '.wav' else '📄 TXT'} | {fname}  ({size_str} | Modified: {mtime_str})\n📂 Folder: {rel_dir}"
            lbl_header = ttk.Label(card, text=header_text, font=("Helvetica Neue", 10, "bold"), background=self.bg_card, foreground=self.fg_dark)
            lbl_header.pack(anchor=tk.W, pady=(0, 6))

            if ext == ".wav":
                # Create controls frame
                ctrl_frame = ttk.Frame(card, style="Card.TFrame")
                ctrl_frame.pack(fill=tk.X, pady=(0, 6))
                
                btn_p = self.create_custom_button(
                    ctrl_frame, "▶ Play Audio", self.accent_green, "white", 
                    lambda p=path: self.play_audio_path(p), font=("Helvetica Neue", 9, "bold"), padx=10, pady=3
                )
                btn_p.pack(side=tk.LEFT, padx=(0, 6))

                btn_s = self.create_custom_button(
                    ctrl_frame, "⏹ Stop", self.accent_red, "white", 
                    self.stop_audio, font=("Helvetica Neue", 9, "bold"), padx=10, pady=3
                )
                btn_s.pack(side=tk.LEFT)

                btn_del = self.create_custom_button(
                    ctrl_frame, "🗑 Delete This Copy", "#ffcdd2", "black", 
                    lambda p=path: self.delete_copy_by_path(p), font=("Helvetica Neue", 9, "bold"), padx=10, pady=3
                )
                btn_del.pack(side=tk.RIGHT)

                if HAS_MATPLOTLIB:
                    spec_frame = ttk.Frame(card, style="Card.TFrame")
                    spec_frame.pack(fill=tk.BOTH, expand=True)
                    self.build_spectrogram_widget(spec_frame, path)
                else:
                    lbl_no_mpl = ttk.Label(card, text="📊 Spectrogram plotting requires 'numpy' and 'matplotlib'.", style="Card.TLabel")
                    lbl_no_mpl.pack(pady=20)
            
            elif ext == ".txt":
                # Create controls frame for TXT as well to hold delete button
                ctrl_frame = ttk.Frame(card, style="Card.TFrame")
                ctrl_frame.pack(fill=tk.X, pady=(0, 6))
                
                btn_del = self.create_custom_button(
                    ctrl_frame, "🗑 Delete This Copy", "#ffcdd2", "black", 
                    lambda p=path: self.delete_copy_by_path(p), font=("Helvetica Neue", 9, "bold"), padx=10, pady=3
                )
                btn_del.pack(side=tk.RIGHT)

                # Annotation list
                ann_text = self.get_annotations_formatted(path)
                
                text_viewer = scrolledtext.ScrolledText(card, 
                                                        bg=self.bg_card_inner, 
                                                        fg=self.fg_dark, 
                                                        insertbackground=self.fg_dark,
                                                        selectbackground=self.accent_blue,
                                                        selectforeground="#ffffff",
                                                        font=("Menlo", 10), 
                                                        height=6, 
                                                        borderwidth=1, 
                                                        relief="solid",
                                                        highlightthickness=0)
                text_viewer.pack(fill=tk.BOTH, expand=True, pady=4)
                text_viewer.insert(tk.END, ann_text)
                text_viewer.configure(state=tk.DISABLED)

        # Scroll to top of preview list
        self.viewer_canvas.yview_moveto(0)

    def play_audio_path(self, wav_path):
        if not wav_path or not os.path.exists(wav_path):
            return

        self.stop_audio()
        self.update_status(f"Playing: {os.path.basename(wav_path)}")
        try:
            self.play_process = subprocess.Popen(["afplay", wav_path])
        except Exception as e:
            self.update_status(f"Failed to play audio: {e}")

    def stop_audio(self):
        if self.play_process:
            try:
                self.play_process.terminate()
            except Exception:
                pass
            self.play_process = None
            self.update_status("Audio stopped.")

    def update_status(self, text):
        self.status_lbl.configure(text=text)

    def delete_selected_copy(self):
        selected = self.paths_tree.selection()
        if not selected:
            messagebox.showinfo("No Selection", "Please select a duplicate file path to delete from the list.")
            return
        self.delete_copy_by_path(selected[0])

    def delete_copy_by_path(self, file_path):
        if not os.path.exists(file_path):
            messagebox.showerror("Error", f"File path does not exist:\n{file_path}")
            return
            
        parent_dir = os.path.dirname(file_path)
        filename = os.path.basename(file_path)
        prefix = self.get_base_prefix(filename)
        
        # Locate sister WAV/TXT files with matching base prefix in the same folder
        to_delete = []
        try:
            for fname in os.listdir(parent_dir):
                fpath = os.path.join(parent_dir, fname)
                if os.path.isfile(fpath) and self.get_base_prefix(fname) == prefix:
                    to_delete.append(fpath)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to inspect parent directory: {e}")
            return

        file_list_str = "\n".join([f"- {os.path.basename(p)}" for p in to_delete])
        confirm = messagebox.askyesno(
            "Confirm Delete", 
            f"Are you sure you want to permanently delete these files from disk?\n\n{file_list_str}\n\nThis action cannot be undone."
        )
        if not confirm:
            return
            
        self.stop_audio()
        
        deleted_count = 0
        failed_deletes = []
        for path in to_delete:
            try:
                os.remove(path)
                deleted_count += 1
            except Exception as e:
                failed_deletes.append(f"{os.path.basename(path)} ({e})")
                
        if failed_deletes:
            errors_str = "\n".join(failed_deletes)
            messagebox.showwarning("Deletion Warning", f"Could not delete some files:\n{errors_str}")

        messagebox.showinfo("Deleted", f"Successfully deleted {deleted_count} files.")
        
        # Trigger scan refresh
        self.start_scan()

    def on_close(self):
        self.stop_audio()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = DuplicateViewerApp(root)
    root.mainloop()
