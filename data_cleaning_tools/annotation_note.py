#!/usr/bin/env python3
"""
Annotation Note Walkthrough & Editor UI
Allows user to walk through Raven selection tables in a directory
and edit only the second-to-last field (Noise Environment) of the Annotation column.
"""

import os
import sys
import csv
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import numpy as np
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


class AnnotationEditorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("📝 Annotation Noise Environment Editor")
        self.root.geometry("1400x850")
        
        # Check platform for cursor setting
        self.is_mac = self.root.tk.call("tk", "windowingsystem") == "aqua"
        self.cursor_type = "pointinghand" if self.is_mac else "hand2"
        
        # --- Theme Palette (Modern Premium Dark Mode) ---
        self.bg_main = "#121212"          # Dark main background
        self.bg_card = "#1c1c1e"          # Sidebar & panels background
        self.bg_card_inner = "#2c2c2e"    # Lighter containers for inputs
        self.bg_card_inner_hover = "#3a3a3c"
        self.fg_dark = "#ffffff"          # White text
        self.fg_muted = "#8e8e93"         # Muted gray text
        self.accent_blue = "#0a84ff"      # Apple Dark Mode blue
        self.accent_blue_hover = "#2b95ff"
        self.accent_green = "#30d158"     # Success Green
        self.accent_green_hover = "#34c759"
        self.accent_red = "#ff453a"       # Error Red
        self.accent_red_hover = "#ff3b30"
        self.border_color = "#3a3a3c"     # Card border
        self.highlight_bg = "#1e3d2f"     # Soft green highlight background for matches
        self.highlight_fg = "#30d158"     # Soft green highlight text for matches
        
        # Set window background
        self.root.configure(bg=self.bg_main)
        
        # --- App State Variables ---
        self.target_dir = tk.StringVar(value=os.path.dirname(os.path.abspath(__file__)))
        self.txt_files = []               # All matching .txt files in the dir
        self.total_txt_count = 0          # Total .txt files in the target directory
        self.file_annotations = {}        # Cache of file_path -> list of annotation strings
        self.filtered_files = []          # Filtered files by search
        self.current_file_idx = -1        # Index of active file in filtered list
        self.current_file_path = None
        
        self.wav_files = []               # All matching .wav files in the dir
        self.filtered_wav_files = []      # Filtered .wav files
        self.txt_to_wav = {}              # Map of txt_file_path -> wav_file_path
        self.wav_to_txt = {}              # Map of wav_file_path -> txt_file_path
        self.play_process = None          # Track running audio play subprocess
        self.temp_wav_path = None         # Track current temporary wav file path
        
        # Active file data
        self.file_headers = []
        self.file_rows = []
        self.annotation_idx = -1
        self.selection_idx = -1
        self.file_changed = False
        
        # Editor variables
        self.noise_preset = tk.StringVar(value="NA")
        self.custom_noise = tk.StringVar(value="")
        self.auto_save_var = tk.BooleanVar(value=True)
        self.search_var = tk.StringVar(value="")
        self.wav_search_var = tk.StringVar(value="")
        
        # New variables for details editing
        self.active_edit_field = 4  # Default: Noise Env (Field 5)
        self.bg_highlight = "#1c2e47" # Deep slate blue highlight for active row
        
        self.target_var = tk.StringVar(value="Target")
        
        self.abiotic_mode = tk.StringVar(value="NA")
        self.abiotic_options = [
            "Abiotic Aircraft",
            "Abiotic Rain",
            "Abiotic Wind",
            "Abiotic Chainsaw",
            "Abiotic Construction",
            "Abiotic River",
            "Abiotic Unknown"
        ]
        self.abiotic_vars = {opt: tk.BooleanVar(value=False) for opt in self.abiotic_options}
        self.custom_abiotic = tk.StringVar(value="")
        
        self.biotic_mode = tk.StringVar(value="NA")
        self.biotic_options = [
            "Biotic Insect",
            "Biotic Bird",
            "Biotic Mammal",
            "Biotic Human",
            "Biotic Amphibian",
            "Biotic Unknown",
        ]
        self.biotic_vars = {opt: tk.BooleanVar(value=False) for opt in self.biotic_options}
        self.custom_biotic = tk.StringVar(value="")
        
        self.species_options = [
            "Hylobates albibarbis_Bornean white-bearded gibbon",
            "Presbytis rubicunda_Red leaf monkey",
            "Pongo pygmaeus wurmbii_Bornean orangutan",
            "Unknown Bird",
            "Unknown Amphibian",
            "Unknown Mammal"
        ]
        self.species_vars = {opt: tk.BooleanVar(value=False) for opt in self.species_options}
        self.custom_species = tk.StringVar(value="")
        
        self.notes_var = tk.StringVar(value="")
        
        # --- Configure Style System ---
        self.setup_styles()
        
        # --- Create Layout ---
        self.create_widgets()
        
        # --- Setup Event Bindings ---
        self.setup_bindings()
        
        # --- Initial Scan ---
        self.scan_directory()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        
        # General ttk config
        style.configure(".", background=self.bg_main, foreground=self.fg_dark)
        style.configure("TFrame", background=self.bg_main)
        style.configure("Card.TFrame", background=self.bg_card)
        style.configure("Inner.TFrame", background=self.bg_card_inner)
        
        style.configure("TLabel", background=self.bg_main, foreground=self.fg_dark, font=("Helvetica Neue", 10))
        style.configure("Card.TLabel", background=self.bg_card, foreground=self.fg_dark, font=("Helvetica Neue", 10))
        style.configure("Inner.TLabel", background=self.bg_card_inner, foreground=self.fg_dark, font=("Helvetica Neue", 10))
        style.configure("Header.TLabel", background=self.bg_main, foreground=self.fg_dark, font=("Helvetica Neue", 16, "bold"))
        style.configure("Subtitle.TLabel", background=self.bg_main, foreground=self.fg_muted, font=("Helvetica Neue", 10))
        
        style.configure("TRadiobutton", background=self.bg_card_inner, foreground=self.fg_dark, font=("Helvetica Neue", 10))
        style.map("TRadiobutton", background=[("active", self.bg_card_inner)], foreground=[("active", self.accent_blue)])
        
        style.configure("TCheckbutton", background=self.bg_card, foreground=self.fg_dark, font=("Helvetica Neue", 10))
        style.map("TCheckbutton", background=[("active", self.bg_card)], foreground=[("active", self.accent_blue)])
        
        # Scrollbars
        style.configure("TScrollbar", background=self.border_color, troughcolor=self.bg_main, borderwidth=0, arrowsize=10)
        
        # Treeview styling
        style.configure("Treeview", 
                        background=self.bg_card, 
                        fieldbackground=self.bg_card, 
                        foreground=self.fg_dark,
                        bordercolor=self.border_color,
                        rowheight=26,
                        font=("Helvetica Neue", 10))
        style.configure("Treeview.Heading", 
                        background=self.bg_card_inner, 
                        foreground=self.fg_dark,
                        borderwidth=1,
                        relief="flat",
                        font=("Helvetica Neue", 10, "bold"))
        style.map("Treeview", 
                  background=[("selected", self.accent_blue)], 
                  foreground=[("selected", "white")])

    def create_custom_button(self, parent, text, bg, fg, command, font=("Helvetica Neue", 10, "bold"), padx=12, pady=6):
        btn = tk.Label(
            parent,
            text=text,
            font=font,
            bg=bg,
            fg=fg,
            padx=padx,
            pady=pady,
            cursor=self.cursor_type,
            relief="flat",
            borderwidth=0
        )
        
        # Compute hover color
        if bg == self.accent_blue:
            hover_bg = self.accent_blue_hover
        elif bg == self.accent_green:
            hover_bg = self.accent_green_hover
        elif bg == self.accent_red:
            hover_bg = self.accent_red_hover
        else:
            hover_bg = self.bg_card_inner_hover
            
        btn.bind("<Enter>", lambda e: btn.configure(bg=hover_bg))
        btn.bind("<Leave>", lambda e: btn.configure(bg=bg))
        btn.bind("<Button-1>", lambda e: command())
        return btn

    def create_widgets(self):
        # ----------------------------------------------------
        # TOP HEADER PANEL (Directory picker & general controls)
        # ----------------------------------------------------
        header_panel = ttk.Frame(self.root, padding=(20, 15, 20, 10))
        header_panel.pack(fill=tk.X)
        
        title_frame = ttk.Frame(header_panel)
        title_frame.pack(side=tk.LEFT)
        
        ttk.Label(title_frame, text="📝 Annotation Noise Editor", style="Header.TLabel").pack(anchor=tk.W)
        ttk.Label(title_frame, text="Walk through selections and edit the Noise Environment field.", style="Subtitle.TLabel").pack(anchor=tk.W, pady=(2, 0))
        
        # Directory picker controls on the right
        dir_frame = ttk.Frame(header_panel)
        dir_frame.pack(side=tk.RIGHT, fill=tk.Y)
        
        ttk.Label(dir_frame, text="Target Folder: ").pack(side=tk.LEFT, padx=(10, 5))
        self.dir_entry = tk.Entry(
            dir_frame, 
            textvariable=self.target_dir, 
            bg=self.bg_card, 
            fg=self.fg_dark, 
            insertbackground=self.fg_dark, 
            relief="flat", 
            width=35,
            highlightbackground=self.border_color,
            highlightcolor=self.accent_blue,
            highlightthickness=1
        )
        self.dir_entry.pack(side=tk.LEFT, padx=5, ipady=4)
        
        self.browse_btn = self.create_custom_button(dir_frame, "Browse...", self.bg_card_inner, self.fg_dark, self.browse_directory)
        self.browse_btn.pack(side=tk.LEFT, padx=5)
        
        self.scan_btn = self.create_custom_button(dir_frame, "🔄 Scan", self.accent_blue, "white", self.scan_directory)
        self.scan_btn.pack(side=tk.LEFT, padx=5)
        
        self.match_btn = self.create_custom_button(dir_frame, "🔗 Match", self.accent_blue, "white", self.match_files)
        self.match_btn.pack(side=tk.LEFT, padx=5)

        # Divider line
        divider = ttk.Frame(self.root, height=1)
        divider.configure(style="Inner.TFrame")
        divider.pack(fill=tk.X, padx=20, pady=(0, 5))

        # ----------------------------------------------------
        # MAIN LAYOUT: Sidebar (left) + Editor & Grid (right)
        # ----------------------------------------------------
        main_container = ttk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 1. Sidebar Frame
        self.sidebar_frame = ttk.Frame(main_container, width=280, padding=10)
        self.sidebar_frame.configure(style="Card.TFrame")
        self.sidebar_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        self.sidebar_frame.pack_propagate(False)
        
        # Sidebar title
        ttk.Label(self.sidebar_frame, text="📁 Selection Files", font=("Helvetica Neue", 11, "bold"), background=self.bg_card).pack(anchor=tk.W, pady=(0, 8))
        
        # Sidebar search
        search_frame = ttk.Frame(self.sidebar_frame)
        search_frame.configure(style="Card.TFrame")
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.search_entry = tk.Entry(
            search_frame,
            textvariable=self.search_var,
            bg=self.bg_card_inner,
            fg=self.fg_dark,
            insertbackground=self.fg_dark,
            relief="flat",
            highlightbackground=self.border_color,
            highlightcolor=self.accent_blue,
            highlightthickness=1
        )
        self.search_entry.pack(fill=tk.X, ipady=4)
        self.search_var.trace_add("write", lambda *args: self.filter_files())
        
        # Wrapper frame for listbox and scrollbars
        listbox_frame = ttk.Frame(self.sidebar_frame)
        listbox_frame.configure(style="Card.TFrame")
        listbox_frame.pack(fill=tk.BOTH, expand=True)
        
        # Listbox for files
        self.file_listbox = tk.Listbox(
            listbox_frame,
            bg=self.bg_card_inner,
            fg=self.fg_dark,
            selectbackground=self.accent_blue,
            selectforeground="white",
            relief="flat",
            highlightbackground=self.border_color,
            highlightcolor=self.accent_blue,
            highlightthickness=1,
            font=("Helvetica Neue", 10)
        )
        self.file_listbox.bind("<<ListboxSelect>>", self.on_file_select)
        
        # File list scrollbars
        file_scroll_y = ttk.Scrollbar(listbox_frame, orient="vertical", command=self.file_listbox.yview)
        file_scroll_x = ttk.Scrollbar(listbox_frame, orient="horizontal", command=self.file_listbox.xview)
        self.file_listbox.configure(yscrollcommand=file_scroll_y.set, xscrollcommand=file_scroll_x.set)
        
        # Position using grid
        self.file_listbox.grid(row=0, column=0, sticky="nsew")
        file_scroll_y.grid(row=0, column=1, sticky="ns")
        file_scroll_x.grid(row=1, column=0, sticky="ew")
        
        listbox_frame.rowconfigure(0, weight=1)
        listbox_frame.columnconfigure(0, weight=1)
        
        # 2. Right Sidebar Frame (WAV files listbox)
        self.wav_sidebar_frame = ttk.Frame(main_container, width=280, padding=10)
        self.wav_sidebar_frame.configure(style="Card.TFrame")
        self.wav_sidebar_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        self.wav_sidebar_frame.pack_propagate(False)
        
        # WAV Sidebar title
        ttk.Label(self.wav_sidebar_frame, text="🔊 Audio Files (.wav)", font=("Helvetica Neue", 11, "bold"), background=self.bg_card).pack(anchor=tk.W, pady=(0, 8))
        
        # WAV Sidebar search
        wav_search_frame = ttk.Frame(self.wav_sidebar_frame)
        wav_search_frame.configure(style="Card.TFrame")
        wav_search_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.wav_search_entry = tk.Entry(
            wav_search_frame,
            textvariable=self.wav_search_var,
            bg=self.bg_card_inner,
            fg=self.fg_dark,
            insertbackground=self.fg_dark,
            relief="flat",
            highlightbackground=self.border_color,
            highlightcolor=self.accent_blue,
            highlightthickness=1
        )
        self.wav_search_entry.pack(fill=tk.X, ipady=4)
        self.wav_search_var.trace_add("write", lambda *args: self.filter_wav_files())
        
        # Wrapper frame for listbox and scrollbars
        wav_listbox_frame = ttk.Frame(self.wav_sidebar_frame)
        wav_listbox_frame.configure(style="Card.TFrame")
        wav_listbox_frame.pack(fill=tk.BOTH, expand=True)
        
        # Listbox for wav files
        self.wav_listbox = tk.Listbox(
            wav_listbox_frame,
            bg=self.bg_card_inner,
            fg=self.fg_dark,
            selectbackground=self.accent_blue,
            selectforeground="white",
            relief="flat",
            highlightbackground=self.border_color,
            highlightcolor=self.accent_blue,
            highlightthickness=1,
            font=("Helvetica Neue", 10)
        )
        self.wav_listbox.bind("<<ListboxSelect>>", self.on_wav_select)
        
        # WAV list scrollbars
        wav_scroll_y = ttk.Scrollbar(wav_listbox_frame, orient="vertical", command=self.wav_listbox.yview)
        wav_scroll_x = ttk.Scrollbar(wav_listbox_frame, orient="horizontal", command=self.wav_listbox.xview)
        self.wav_listbox.configure(yscrollcommand=wav_scroll_y.set, xscrollcommand=wav_scroll_x.set)
        
        # Position using grid
        self.wav_listbox.grid(row=0, column=0, sticky="nsew")
        wav_scroll_y.grid(row=0, column=1, sticky="ns")
        wav_scroll_x.grid(row=1, column=0, sticky="ew")
        
        wav_listbox_frame.rowconfigure(0, weight=1)
        wav_listbox_frame.columnconfigure(0, weight=1)
        
        # 3. Middle Content Frame (Table + Spectrogram + Editor)
        content_frame = ttk.Frame(main_container)
        content_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 2a. Navigation & Info Bar
        nav_bar = ttk.Frame(content_frame, padding=5)
        nav_bar.pack(fill=tk.X, pady=(0, 8))
        
        self.prev_btn = self.create_custom_button(nav_bar, "◀ Previous File", self.bg_card_inner, self.fg_dark, self.prev_file)
        self.prev_btn.pack(side=tk.LEFT, padx=5)
        
        self.file_info_label = ttk.Label(nav_bar, text="No files loaded.", font=("Helvetica Neue", 11, "bold"))
        self.file_info_label.pack(side=tk.LEFT, padx=15, expand=True)
        
        # Status Light
        self.status_light = tk.Label(nav_bar, text="●", fg=self.fg_muted, font=("Helvetica", 14), bg=self.bg_main)
        self.status_light.pack(side=tk.LEFT, padx=(0, 5))
        self.status_text = ttk.Label(nav_bar, text="No changes", style="Subtitle.TLabel")
        self.status_text.pack(side=tk.LEFT, padx=(0, 15))
        
        self.next_btn = self.create_custom_button(nav_bar, "Next File ▶", self.bg_card_inner, self.fg_dark, self.next_file)
        self.next_btn.pack(side=tk.RIGHT, padx=5)
        
        # 2b. Middle Area: Expanded Breakdown Chart (No Table needed)
        self.breakdown_container = ttk.Frame(content_frame, padding=20)
        self.breakdown_container.configure(style="Card.TFrame")
        self.breakdown_container.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        ttk.Label(self.breakdown_container, text="📋 Annotation Details Chart (Click any row to edit)", font=("Helvetica Neue", 12, "bold"), background=self.bg_card).pack(anchor=tk.W, pady=(0, 10))
        
        # Detail grid container
        grid_frame = ttk.Frame(self.breakdown_container, padding=5)
        grid_frame.configure(style="Card.TFrame")
        grid_frame.pack(fill=tk.BOTH, expand=True)
        
        self.row_frames = []
        self.row_titles = []
        self.row_values = []
        
        field_labels = [
            "1. Target Status:",
            "2. Abiotic Sources:",
            "3. Biotic Sources:",
            "4. Species List:",
            "5. Noise Env (Edit):",
            "6. Notes:"
        ]
        
        for i in range(6):
            # Create interactive row frame
            f = tk.Frame(grid_frame, bg=self.bg_highlight if i == self.active_edit_field else self.bg_card_inner, padx=15, pady=8)
            f.pack(fill=tk.X, pady=4)
            f.configure(cursor=self.cursor_type)
            
            fg_color = self.accent_blue if i == self.active_edit_field else self.fg_muted
            bg_color = self.bg_highlight if i == self.active_edit_field else self.bg_card_inner
            
            t_lbl = tk.Label(f, text=field_labels[i], font=("Helvetica Neue", 11, "bold"), fg=fg_color, bg=bg_color, width=20, anchor=tk.W, cursor=self.cursor_type)
            t_lbl.pack(side=tk.LEFT)
            
            v_lbl = tk.Label(f, text="—", font=("Helvetica Neue", 11), fg=self.fg_dark, bg=bg_color, wraplength=700, justify=tk.LEFT, cursor=self.cursor_type)
            v_lbl.pack(side=tk.LEFT, padx=15, fill=tk.X, expand=True, anchor=tk.W)
            
            self.row_frames.append(f)
            self.row_titles.append(t_lbl)
            self.row_values.append(v_lbl)
            
            # Setup interactive bindings with scope-captured indices
            f.bind("<Enter>", lambda e, idx=i: self.on_row_hover(e, idx, True))
            f.bind("<Leave>", lambda e, idx=i: self.on_row_hover(e, idx, False))
            f.bind("<Button-1>", lambda e, idx=i: self.switch_edit_field(idx))
            
            t_lbl.bind("<Enter>", lambda e, idx=i: self.on_row_hover(e, idx, True))
            t_lbl.bind("<Leave>", lambda e, idx=i: self.on_row_hover(e, idx, False))
            t_lbl.bind("<Button-1>", lambda e, idx=i: self.switch_edit_field(idx))
            
            v_lbl.bind("<Enter>", lambda e, idx=i: self.on_row_hover(e, idx, True))
            v_lbl.bind("<Leave>", lambda e, idx=i: self.on_row_hover(e, idx, False))
            v_lbl.bind("<Button-1>", lambda e, idx=i: self.switch_edit_field(idx))
            
        # 2b2. Spectrogram Container
        self.spectrogram_container = ttk.Frame(content_frame, padding=10)
        self.spectrogram_container.configure(style="Card.TFrame")
        self.spectrogram_container.pack(fill=tk.X, pady=(0, 10))
        self.spectrogram_container.pack_propagate(False)
        self.spectrogram_container.configure(height=240)
        
        # Spectrogram Header & Player Controls
        spectrogram_header = ttk.Frame(self.spectrogram_container, style="Card.TFrame")
        spectrogram_header.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(spectrogram_header, text="📊 Spectrogram & Audio Player", font=("Helvetica Neue", 11, "bold"), background=self.bg_card).pack(side=tk.LEFT)
        
        self.play_btn = self.create_custom_button(
            spectrogram_header, "▶ Play", self.accent_green, "white", self.play_audio, font=("Helvetica Neue", 9, "bold"), padx=8, pady=3
        )
        self.play_btn.pack(side=tk.RIGHT, padx=5)
        
        self.stop_btn = self.create_custom_button(
            spectrogram_header, "⏹ Stop", self.accent_red, "white", self.stop_audio, font=("Helvetica Neue", 9, "bold"), padx=8, pady=3
        )
        self.stop_btn.pack(side=tk.RIGHT, padx=5)
        
        if HAS_MATPLOTLIB:
            self.setup_spectrogram_canvas(self.spectrogram_container)
        else:
            self.fallback_label = ttk.Label(
                self.spectrogram_container,
                text="📊 Spectrogram & Audio Player requires numpy & matplotlib.\nRun: pip3 install numpy matplotlib",
                foreground=self.accent_red,
                font=("Helvetica Neue", 11, "bold"),
                anchor=tk.CENTER,
                justify=tk.CENTER
            )
            self.fallback_label.pack(expand=True)
            
        # 2c. Editor Frame
        self.editor_frame = ttk.Frame(content_frame, padding=15)
        self.editor_frame.configure(style="Card.TFrame")
        self.editor_frame.pack(fill=tk.X)
        
        # Title that displays active field name
        self.editor_title_lbl = ttk.Label(self.editor_frame, text="✏️ Edit Noise Environment", font=("Helvetica Neue", 11, "bold"), background=self.bg_card)
        self.editor_title_lbl.pack(anchor=tk.W, pady=(0, 10))
        
        # Dynamic content subframe
        self.editor_content_frame = ttk.Frame(self.editor_frame, style="Card.TFrame")
        self.editor_content_frame.pack(fill=tk.X, anchor=tk.W, pady=5)
        
        # Real-time preview container
        preview_frame = ttk.Frame(self.editor_frame, style="Card.TFrame")
        preview_frame.pack(fill=tk.X, anchor=tk.W, pady=5)
        
        ttk.Label(preview_frame, text="Preview Result:", background=self.bg_card, font=("Helvetica Neue", 10, "bold")).pack(side=tk.LEFT, padx=(0, 15))
        
        self.preview_text = tk.Text(
            preview_frame,
            font=("Courier New", 10, "bold"),
            fg=self.accent_blue,
            bg=self.bg_card_inner,
            height=2,
            width=70,
            relief="flat",
            wrap=tk.WORD,
            highlightbackground=self.border_color,
            highlightthickness=1,
            padx=5,
            pady=5
        )
        self.preview_text.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.preview_text.configure(state=tk.DISABLED)
        
        # Editor Action Buttons Frame
        action_btn_frame = ttk.Frame(self.editor_frame)
        action_btn_frame.configure(style="Card.TFrame")
        action_btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.apply_all_btn = self.create_custom_button(
            action_btn_frame, "Apply Changes to Both Rows", self.accent_blue, "white", self.apply_to_all_rows, padx=20
        )
        self.apply_all_btn.pack(side=tk.LEFT)

        # ----------------------------------------------------
        # BOTTOM STATUS & SAVE BAR
        # ----------------------------------------------------
        bottom_bar = ttk.Frame(self.root, padding=(20, 10, 20, 15))
        bottom_bar.pack(fill=tk.X, side=tk.BOTTOM)
        
        # Auto-save checkbox
        self.auto_save_cb = ttk.Checkbutton(
            bottom_bar, 
            text="Auto-save on file change", 
            variable=self.auto_save_var
        )
        self.auto_save_cb.pack(side=tk.LEFT, padx=5)
        
        # Keyboard help
        self.kbd_help = ttk.Label(
            bottom_bar, 
            text="Shortcuts: [←/→] Prev/Next File | [Cmd+S] Save | [Cmd+Enter] Apply to Both Rows", 
            style="Subtitle.TLabel"
        )
        self.kbd_help.pack(side=tk.LEFT, padx=30)
        
        # Save button on the right
        self.save_btn = self.create_custom_button(
            bottom_bar, "💾 Save Current File", self.accent_green, "white", self.save_current_file, font=("Helvetica Neue", 11, "bold"), padx=20, pady=8
        )
        self.save_btn.pack(side=tk.RIGHT, padx=5)
        
        # File count label
        self.file_count_lbl = ttk.Label(
            bottom_bar,
            text="Selected Path: 0 .txt files",
            style="Subtitle.TLabel"
        )
        self.file_count_lbl.pack(side=tk.RIGHT, padx=20)
        
        # Initialize default editor content
        self.rebuild_editor_panel()

    def setup_bindings(self):
        # Bind keyboard shortcuts
        self.root.bind("<Command-s>", self.save_shortcut)
        self.root.bind("<Control-s>", self.save_shortcut)
        
        self.root.bind("<Left>", self.prev_file_shortcut)
        self.root.bind("<Right>", self.next_file_shortcut)
        
        # Apply Row shortcut
        self.root.bind("<Command-Return>", self.apply_row_shortcut)
        self.root.bind("<Control-Return>", self.apply_row_shortcut)
        
        # Space shortcut to toggle play/stop
        self.root.bind("<space>", self.space_shortcut)
        
        # Numeric shortcuts to switch active edit field (1-6)
        self.root.bind("1", lambda e: self.num_shortcut(0))
        self.root.bind("2", lambda e: self.num_shortcut(1))
        self.root.bind("3", lambda e: self.num_shortcut(2))
        self.root.bind("4", lambda e: self.num_shortcut(3))
        self.root.bind("5", lambda e: self.num_shortcut(4))
        self.root.bind("6", lambda e: self.num_shortcut(5))
        
        # Click outside to clear focus from text/entry widgets
        self.root.bind("<Button-1>", self.handle_click_outside)

    # --- Directory Scanning & Browsing ---
    def browse_directory(self):
        folder = filedialog.askdirectory(initialdir=self.target_dir.get())
        if folder:
            self.target_dir.set(folder)
            self.scan_directory()

    def scan_directory(self):
        folder = self.target_dir.get().strip()
        if not folder or not os.path.isdir(folder):
            self.update_status_bar("Invalid target directory path.", is_error=True)
            if hasattr(self, 'file_count_lbl'):
                self.file_count_lbl.configure(text="Selected Path: 0 .txt files (Matching: 0)")
            return
            
        txt_files = []
        self.file_annotations = {}
        self.total_txt_count = 0
        for root_dir, _, files in os.walk(folder):
            # Skip hidden dirs and python cache
            if "__pycache__" in root_dir or "/." in root_dir or "\\." in root_dir:
                continue
            for file in files:
                if file.endswith(".txt"):
                    self.total_txt_count += 1
                    file_path = os.path.join(root_dir, file)
                    # Quickly check if it has the selection table header
                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            content = f.read()
                        if not content.strip():
                            continue
                        lines = content.splitlines()
                        if lines and "Selection" in lines[0] and "Annotation" in lines[0]:
                            txt_files.append(file_path)
                            # Cache the annotations
                            headers = [h.strip() for h in lines[0].split("\t")]
                            if "Annotation" in headers:
                                ann_idx = headers.index("Annotation")
                                annotations = []
                                for line in lines[1:]:
                                    if line.strip():
                                        cols = [c.strip() for c in line.split("\t")]
                                        if ann_idx < len(cols):
                                            annotations.append(cols[ann_idx])
                                self.file_annotations[file_path] = annotations
                    except:
                        pass
        
        txt_files.sort()
        self.txt_files = txt_files
        
        # Scan for WAV files too
        self.wav_files = []
        for root_dir, _, files in os.walk(folder):
            if "__pycache__" in root_dir or "/." in root_dir or "\\." in root_dir:
                continue
            for file in files:
                if file.lower().endswith(".wav"):
                    self.wav_files.append(os.path.join(root_dir, file))
        self.wav_files.sort()
        
        # Build mappings
        self.txt_to_wav = {}
        self.wav_to_txt = {}
        txt_prefixes = {}
        for txt_path in self.txt_files:
            prefix = self.get_file_prefix(os.path.basename(txt_path))
            txt_prefixes[prefix] = txt_path
            
        for wav_path in self.wav_files:
            prefix = os.path.splitext(os.path.basename(wav_path))[0]
            if prefix in txt_prefixes:
                txt_path = txt_prefixes[prefix]
                self.txt_to_wav[txt_path] = wav_path
                self.wav_to_txt[wav_path] = txt_path
                
        self.filter_files()
        self.filter_wav_files()
        
        self.update_status_bar(f"Scanned {len(self.txt_files)} selection files and {len(self.wav_files)} audio files.")

    def match_files(self):
        # Scan and match files explicitly
        folder = self.target_dir.get().strip()
        if not folder or not os.path.isdir(folder):
            self.update_status_bar("Invalid target directory path.", is_error=True)
            return
            
        # Run standard scan directory which scans and matches
        self.scan_directory()
        
        # Count matched pairs
        matched_count = len(self.txt_to_wav)
        messagebox.showinfo("Matching Complete", f"Found {len(self.txt_files)} selection files and {len(self.wav_files)} .wav files.\nSuccessfully matched {matched_count} pairs.")
        
        # Automatically select and plot the matching wav for current txt if it exists
        self.sync_wav_selection_to_current_txt()

    def filter_wav_files(self):
        search_term = self.wav_search_var.get().lower().strip()
        
        if not search_term:
            self.filtered_wav_files = list(self.wav_files)
        else:
            self.filtered_wav_files = []
            for w in self.wav_files:
                if search_term in os.path.basename(w).lower():
                    self.filtered_wav_files.append(w)
                    
        # Update Listbox
        self.wav_listbox.delete(0, tk.END)
        for w in self.filtered_wav_files:
            self.wav_listbox.insert(tk.END, os.path.basename(w))
            
        self.refresh_wav_listbox_colors()
        
        # Attempt to select the matching wav in the listbox if current_file has a match
        self.sync_wav_selection_to_current_txt()

    def refresh_wav_listbox_colors(self):
        for idx, w in enumerate(self.filtered_wav_files):
            # Highlight matched items in soft green
            if w in self.wav_to_txt:
                self.wav_listbox.itemconfig(idx, bg=self.highlight_bg, fg=self.highlight_fg)
            else:
                self.wav_listbox.itemconfig(idx, bg=self.bg_card_inner, fg=self.fg_dark)

    def on_wav_select(self, event=None):
        self.stop_audio()
        if not self.wav_listbox.curselection():
            return
            
        selected_idx = self.wav_listbox.curselection()[0]
        selected_wav = self.filtered_wav_files[selected_idx]
        
        # Plot spectrogram
        self.plot_spectrogram(selected_wav)
        
        # Check if there is a matching .txt file
        if selected_wav in self.wav_to_txt:
            matching_txt = self.wav_to_txt[selected_wav]
            if matching_txt in self.filtered_files:
                txt_idx = self.filtered_files.index(matching_txt)
                if txt_idx != self.current_file_idx:
                    # Prompt for unsaved changes before moving
                    if not self.prompt_unsaved_changes():
                        # Revert selection
                        self.sync_wav_selection_to_current_txt()
                        return
                    self.current_file_idx = txt_idx
                    self.file_listbox.select_clear(0, tk.END)
                    self.file_listbox.select_set(txt_idx)
                    self.file_listbox.see(txt_idx)
                    self.load_file(matching_txt)

    def sync_wav_selection_to_current_txt(self):
        if self.current_file_path and self.current_file_path in self.txt_to_wav:
            matching_wav = self.txt_to_wav[self.current_file_path]
            if matching_wav in self.filtered_wav_files:
                idx = self.filtered_wav_files.index(matching_wav)
                self.wav_listbox.select_clear(0, tk.END)
                self.wav_listbox.select_set(idx)
                self.wav_listbox.see(idx)
                # Plot spectrogram of matching wav
                self.plot_spectrogram(matching_wav)
            else:
                self.plot_spectrogram(matching_wav)
        else:
            self.wav_listbox.select_clear(0, tk.END)
            self.plot_spectrogram(None)

    def setup_spectrogram_canvas(self, parent):
        self.fig = Figure(figsize=(5, 2.2), dpi=100, facecolor="#1c1c1e")
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor("#121212")
        
        # Configure axes colors to fit the dark theme
        self.ax.tick_params(colors="#ffffff", labelsize=8)
        self.ax.xaxis.label.set_color("#8e8e93")
        self.ax.yaxis.label.set_color("#8e8e93")
        for spine in self.ax.spines.values():
            spine.set_color("#3a3a3c")
            
        self.ax.set_title("Spectrogram", color="#ffffff", fontsize=10, fontweight="bold")
        self.ax.set_xlabel("Time (s)", fontsize=8)
        self.ax.set_ylabel("Frequency (Hz)", fontsize=8)
        
        self.fig.tight_layout()
        
        # Embed canvas in Tkinter parent
        self.canvas = FigureCanvasTkAgg(self.fig, master=parent)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.configure(bg="#1c1c1e", highlightthickness=0)
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)

    def plot_spectrogram(self, wav_path):
        if not HAS_MATPLOTLIB:
            return
            
        self.ax.clear()
        self.ax.set_facecolor("#121212")
        
        if not wav_path or not os.path.exists(wav_path):
            self.ax.text(0.5, 0.5, "No Matching Audio Loaded", 
                         color="#8e8e93", ha="center", va="center", transform=self.ax.transAxes)
            self.ax.set_title("Spectrogram (No File)", color="#ffffff", fontsize=10, fontweight="bold")
            self.ax.set_xlim(0, 3)
            self.ax.set_ylim(0, 4000)
            self.fig.tight_layout()
            self.canvas.draw()
            return
            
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
                    
            # Use matplotlib's specgram to plot
            # Fs is the sampling rate
            # NFFT: window size. e.g. 512
            self.ax.specgram(
                data, 
                NFFT=512, 
                Fs=framerate, 
                noverlap=256, 
                cmap="viridis"
            )
            
            self.ax.set_title(f"Spectrogram: {os.path.basename(wav_path)}", color="#ffffff", fontsize=10, fontweight="bold")
            self.ax.set_xlabel("Time (s)", fontsize=8)
            self.ax.set_ylabel("Frequency (Hz)", fontsize=8)
            
            self.ax.set_ylim(0, 4000)
            self.ax.set_xlim(0, 3)
            
            self.ax.tick_params(colors="#ffffff", labelsize=8)
            self.ax.xaxis.label.set_color("#8e8e93")
            self.ax.yaxis.label.set_color("#8e8e93")
            for spine in self.ax.spines.values():
                spine.set_color("#3a3a3c")
                
            self.fig.tight_layout()
            self.canvas.draw()
            
        except Exception as e:
            self.ax.text(0.5, 0.5, f"Error plotting: {str(e)[:30]}", 
                         color="#ff453a", ha="center", va="center", transform=self.ax.transAxes)
            self.ax.set_title("Spectrogram Error", color="#ff453a", fontsize=10, fontweight="bold")
            self.ax.set_xlim(0, 3)
            self.ax.set_ylim(0, 4000)
            self.fig.tight_layout()
            self.canvas.draw()

    def play_audio(self):
        wav_path = None
        # Get matching wav path
        if self.current_file_path and hasattr(self, 'txt_to_wav') and self.current_file_path in self.txt_to_wav:
            wav_path = self.txt_to_wav[self.current_file_path]
        else:
            # Fallback to selected wav in listbox
            if self.wav_listbox.curselection():
                selected_idx = self.wav_listbox.curselection()[0]
                wav_path = self.filtered_wav_files[selected_idx]
                
        if not wav_path or not os.path.exists(wav_path):
            self.update_status_bar("No audio file available to play.", is_error=True)
            return
            
        self.stop_audio()
        
        try:
            import wave
            import tempfile
            import subprocess
            
            # Read original wav file
            with wave.open(wav_path, 'rb') as wav_file:
                params = wav_file.getparams()
                nchannels, sampwidth, framerate, nframes = params[:4]
                str_data = wav_file.readframes(nframes)
                
                # Determine correct dtype
                if sampwidth == 2:
                    dtype = np.int16
                    min_val, max_val = -32768, 32767
                elif sampwidth == 4:
                    dtype = np.int32
                    min_val, max_val = -2147483648, 2147483647
                elif sampwidth == 1:
                    dtype = np.uint8
                    min_val, max_val = 0, 255
                else:
                    dtype = np.int16
                    min_val, max_val = -32768, 32767
                    
                data = np.frombuffer(str_data, dtype=dtype)
                
                # Apply low-pass filter (ideal brick-wall filter at 4000Hz)
                if nchannels > 1:
                    # Multi-channel processing: process each channel separately
                    data = data.reshape(-1, nchannels)
                    filtered_channels = []
                    for c in range(nchannels):
                        channel_data = data[:, c]
                        fft_data = np.fft.rfft(channel_data)
                        freqs = np.fft.rfftfreq(len(channel_data), d=1.0/framerate)
                        fft_data[freqs > 4000] = 0
                        filtered_c = np.fft.irfft(fft_data, n=len(channel_data))
                        filtered_channels.append(filtered_c)
                    filtered_data = np.column_stack(filtered_channels)
                else:
                    # Monophonic processing
                    fft_data = np.fft.rfft(data)
                    freqs = np.fft.rfftfreq(len(data), d=1.0/framerate)
                    fft_data[freqs > 4000] = 0
                    filtered_data = np.fft.irfft(fft_data, n=len(data))
                
                # Clip data to avoid integer overflow and cast back to original dtype
                filtered_data = np.clip(filtered_data, min_val, max_val).astype(dtype)
                
            # Save the filtered audio to a temporary file
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            self.temp_wav_path = temp_file.name
            temp_file.close() # Close it so wave can open and write to it
            
            with wave.open(self.temp_wav_path, 'wb') as out_wav:
                out_wav.setnchannels(nchannels)
                out_wav.setsampwidth(sampwidth)
                out_wav.setframerate(framerate)
                out_wav.writeframes(filtered_data.tobytes())
                
            # Start background subprocess using afplay (built-in macOS command)
            self.play_process = subprocess.Popen(["afplay", self.temp_wav_path])
            self.update_status_bar(f"Playing filtered audio (<4000Hz): {os.path.basename(wav_path)}")
        except Exception as e:
            self.update_status_bar(f"Error filtering or playing audio: {e}", is_error=True)
            # Cleanup if failed
            if hasattr(self, 'temp_wav_path') and self.temp_wav_path:
                try:
                    if os.path.exists(self.temp_wav_path):
                        os.remove(self.temp_wav_path)
                except:
                    pass
                self.temp_wav_path = None

    def play_audio_direct(self, wav_path):
        """Helper to play any wav directly (internal use)"""
        if not wav_path or not os.path.exists(wav_path):
            return
        self.stop_audio()
        try:
            import subprocess
            self.play_process = subprocess.Popen(["afplay", wav_path])
        except:
            pass

    def stop_audio(self):
        if hasattr(self, 'play_process') and self.play_process:
            try:
                self.play_process.terminate()
            except:
                pass
            self.play_process = None
            self.update_status_bar("Audio playback stopped.")
            
        # Clean up temporary WAV file
        if hasattr(self, 'temp_wav_path') and self.temp_wav_path:
            try:
                if os.path.exists(self.temp_wav_path):
                    os.remove(self.temp_wav_path)
            except:
                pass
            self.temp_wav_path = None

    def filter_files(self):
        search_term = self.search_var.get().lower().strip()
        
        # Check unsaved changes before filtering if it changes current active index
        if self.file_changed and not self.auto_save_var.get():
            # If search filters out our current file or changes list, we might want to warn
            # For simplicity, we just save/warn before running filter or handle it in file transition
            pass
            
        if not search_term:
            self.filtered_files = list(self.txt_files)
        else:
            self.filtered_files = []
            for f in self.txt_files:
                # Match filename
                if search_term in os.path.basename(f).lower():
                    self.filtered_files.append(f)
                    continue
                # Match annotation details (case-insensitive)
                file_anns = self.file_annotations.get(f, [])
                if any(search_term in ann.lower() for ann in file_anns):
                    self.filtered_files.append(f)
            
        # Update Listbox
        self.file_listbox.delete(0, tk.END)
        for f in self.filtered_files:
            self.file_listbox.insert(tk.END, os.path.basename(f))
            
        # Refresh highlighting colors
        self.refresh_listbox_item_colors()
            
        # Update matching count label
        if hasattr(self, 'file_count_lbl'):
            self.file_count_lbl.configure(text=f"Selected Path: {self.total_txt_count} .txt files (Matching: {len(self.filtered_files)})")
            
        # Reselect first file if available
        if self.filtered_files:
            self.current_file_idx = 0
            self.load_file(self.filtered_files[0])
            self.file_listbox.select_set(0)
        else:
            self.current_file_idx = -1
            self.unload_active_file()

    def unload_active_file(self):
        self.current_file_path = None
        self.file_headers = []
        self.file_rows = []
        self.annotation_idx = -1
        self.selection_idx = -1
        self.file_changed = False
        
        self.file_info_label.configure(text="No files match filter.")
        self.status_light.configure(fg=self.fg_muted)
        self.status_text.configure(text="No changes")
        
        self.update_preview("")

    def refresh_listbox_item_colors(self):
        search_term = self.search_var.get().lower().strip()
        for idx, f in enumerate(self.filtered_files):
            has_annotation_match = False
            if search_term:
                file_anns = self.file_annotations.get(f, [])
                for ann in file_anns:
                    if search_term in ann.lower():
                        has_annotation_match = True
                        break
            if has_annotation_match:
                self.file_listbox.itemconfig(idx, bg=self.highlight_bg, fg=self.highlight_fg)
            else:
                self.file_listbox.itemconfig(idx, bg=self.bg_card_inner, fg=self.fg_dark)

    # --- File Navigation & Data Loading ---
    def on_file_select(self, event=None):
        if not self.file_listbox.curselection():
            return
            
        selected_idx = self.file_listbox.curselection()[0]
        if selected_idx == self.current_file_idx:
            return # Already loaded
            
        # Check unsaved changes in current file before loading new one
        if not self.prompt_unsaved_changes():
            # Revert listbox selection
            self.file_listbox.select_clear(0, tk.END)
            self.file_listbox.select_set(self.current_file_idx)
            return
            
        self.current_file_idx = selected_idx
        self.load_file(self.filtered_files[self.current_file_idx])

    def load_file(self, file_path):
        self.stop_audio()
        self.current_file_path = file_path
        self.file_changed = False
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            self.update_status_bar(f"Error reading {os.path.basename(file_path)}: {e}", is_error=True)
            return
            
        lines = content.splitlines()
        if not lines:
            self.update_status_bar("File is empty.", is_error=True)
            return
            
        # Parse headers
        header_line = lines[0]
        self.file_headers = [h.strip() for h in header_line.split("\t")]
        
        if "Selection" not in self.file_headers or "Annotation" not in self.file_headers:
            self.update_status_bar("Invalid selections table structure.", is_error=True)
            return
            
        self.annotation_idx = self.file_headers.index("Annotation")
        self.selection_idx = self.file_headers.index("Selection")
        
        # Parse data rows
        self.file_rows = []
        for line in lines[1:]:
            if not line.strip():
                continue
            cols = line.split("\t")
            # Strip trailing / leading spaces from fields
            cols = [c.strip() for c in cols]
            self.file_rows.append(cols)
            
        # Update UI info
        self.file_info_label.configure(
            text=f"File {self.current_file_idx + 1} of {len(self.filtered_files)}: {os.path.basename(file_path)}"
        )
        self.mark_file_clean()
        
        # Load the active field value to the editor controls
        if self.file_rows:
            first_row_annotation = self.file_rows[0][self.annotation_idx]
            
            # Rebuild the editor panel and populate inputs for the active edit field
            self.rebuild_editor_panel()
            self.load_active_field_to_ui()
            
            # This will update the preview and the Breakdown Details Chart
            self.update_preview(first_row_annotation)
            
            # Sync selection to wav
            self.sync_wav_selection_to_current_txt()

    # --- Navigation Helpers ---
    def prev_file(self):
        if not self.filtered_files or self.current_file_idx <= 0:
            self.update_status_bar("Already at first file.")
            return
            
        if not self.prompt_unsaved_changes():
            return
            
        self.current_file_idx -= 1
        self.file_listbox.select_clear(0, tk.END)
        self.file_listbox.select_set(self.current_file_idx)
        self.load_file(self.filtered_files[self.current_file_idx])

    def next_file(self):
        if not self.filtered_files or self.current_file_idx >= len(self.filtered_files) - 1:
            self.update_status_bar("Already at last file.")
            return
            
        if not self.prompt_unsaved_changes():
            return
            
        self.current_file_idx += 1
        self.file_listbox.select_clear(0, tk.END)
        self.file_listbox.select_set(self.current_file_idx)
        self.load_file(self.filtered_files[self.current_file_idx])

    def prev_file_shortcut(self, event=None):
        focus_widget = self.root.focus_get()
        if isinstance(focus_widget, (tk.Entry, tk.Text)):
            return # Let standard typing navigation take place
        self.prev_file()

    def next_file_shortcut(self, event=None):
        focus_widget = self.root.focus_get()
        if isinstance(focus_widget, (tk.Entry, tk.Text)):
            return # Let standard typing navigation take place
        self.next_file()

    # --- Editing Logic ---
    def on_preset_select(self):
        if hasattr(self, 'loading_file') and self.loading_file:
            return
        # If user selects preset, clear custom text
        self.custom_noise.set("")
        self.update_preview_from_ui()
 
    def on_custom_type(self):
        if hasattr(self, 'loading_file') and self.loading_file:
            return
        # If user types in custom, clear the preset selection
        val = self.custom_noise.get().strip()
        if val:
            self.noise_preset.set("")
        self.update_preview_from_ui()
 
    def on_row_hover(self, event, field_idx, is_enter):
        # Only hover if it is NOT the currently active edit field
        if field_idx == self.active_edit_field:
            return
        bg_color = self.bg_card_inner_hover if is_enter else self.bg_card_inner
        self.row_frames[field_idx].configure(bg=bg_color)
        self.row_titles[field_idx].configure(bg=bg_color)
        self.row_values[field_idx].configure(bg=bg_color)

    def switch_edit_field(self, field_idx):
        self.active_edit_field = field_idx
        
        # Update row frames highlight colors
        for idx, frame in enumerate(self.row_frames):
            bg_color = self.bg_highlight if idx == self.active_edit_field else self.bg_card_inner
            fg_title = self.accent_blue if idx == self.active_edit_field else self.fg_muted
            
            frame.configure(bg=bg_color)
            self.row_titles[idx].configure(bg=bg_color, fg=fg_title)
            self.row_values[idx].configure(bg=bg_color)
            
        self.rebuild_editor_panel()
        self.load_active_field_to_ui()

    def rebuild_editor_panel(self):
        # Clear editor subframe
        for child in self.editor_content_frame.winfo_children():
            child.destroy()
            
        field_names = [
            "1. Target Status",
            "2. Abiotic Sources",
            "3. Biotic Sources",
            "4. Species List",
            "5. Noise Environment",
            "6. Additional Notes"
        ]
        
        # Re-set header text
        self.editor_title_lbl.configure(
            text=f"✏️ Edit Field: {field_names[self.active_edit_field]}"
        )
        
        # Rebuild based on field index
        if self.active_edit_field == 0:
            # Target Status (presets: Target, Not-Target)
            presets_inner = ttk.Frame(self.editor_content_frame, padding=5, style="Inner.TFrame")
            presets_inner.pack(fill=tk.X, anchor=tk.W, pady=5)
            
            for opt in ["Target", "Not-Target"]:
                rb = ttk.Radiobutton(
                    presets_inner,
                    text=opt,
                    variable=self.target_var,
                    value=opt,
                    command=self.update_preview_from_ui
                )
                rb.pack(side=tk.LEFT, padx=20, pady=5)
                
        elif self.active_edit_field == 1:
            # Abiotic Sources
            inner_top = ttk.Frame(self.editor_content_frame)
            inner_top.pack(fill=tk.X, anchor=tk.W)
            
            rb_na = ttk.Radiobutton(inner_top, text="NA", variable=self.abiotic_mode, value="NA", command=self.toggle_abiotic_controls)
            rb_na.pack(side=tk.LEFT, padx=10)
            rb_abi = ttk.Radiobutton(inner_top, text="Abiotic_", variable=self.abiotic_mode, value="Abiotic_", command=self.toggle_abiotic_controls)
            rb_abi.pack(side=tk.LEFT, padx=10)
            
            self.abiotic_sub_frame = ttk.Frame(self.editor_content_frame, padding=5, style="Inner.TFrame")
            self.abiotic_sub_frame.pack(fill=tk.X, anchor=tk.W, pady=5)
            
            # Checkboxes for options
            for idx, opt in enumerate(self.abiotic_options):
                cb = ttk.Checkbutton(
                    self.abiotic_sub_frame,
                    text=opt.replace("Abiotic ", ""),
                    variable=self.abiotic_vars[opt],
                    command=self.update_preview_from_ui
                )
                cb.grid(row=idx // 4, column=idx % 4, sticky=tk.W, padx=10, pady=4)
                
            custom_frame = ttk.Frame(self.editor_content_frame)
            custom_frame.pack(fill=tk.X, anchor=tk.W, pady=5)
            ttk.Label(custom_frame, text="Or Custom:").pack(side=tk.LEFT, padx=(10, 5))
            
            entry = tk.Entry(
                custom_frame,
                textvariable=self.custom_abiotic,
                bg=self.bg_card_inner,
                fg=self.fg_dark,
                insertbackground=self.fg_dark,
                relief="flat",
                width=30,
                highlightbackground=self.border_color,
                highlightcolor=self.accent_blue,
                highlightthickness=1
            )
            entry.pack(side=tk.LEFT, padx=5, ipady=3)
            self.custom_abiotic.trace_add("write", lambda *args: self.handle_custom_abiotic())
            
        elif self.active_edit_field == 2:
            # Biotic Sources
            inner_top = ttk.Frame(self.editor_content_frame)
            inner_top.pack(fill=tk.X, anchor=tk.W)
            
            rb_na = ttk.Radiobutton(inner_top, text="NA", variable=self.biotic_mode, value="NA", command=self.toggle_biotic_controls)
            rb_na.pack(side=tk.LEFT, padx=10)
            rb_bio = ttk.Radiobutton(inner_top, text="Biotic_", variable=self.biotic_mode, value="Biotic_", command=self.toggle_biotic_controls)
            rb_bio.pack(side=tk.LEFT, padx=10)
            
            self.biotic_sub_frame = ttk.Frame(self.editor_content_frame, padding=5, style="Inner.TFrame")
            self.biotic_sub_frame.pack(fill=tk.X, anchor=tk.W, pady=5)
            
            for idx, opt in enumerate(self.biotic_options):
                cb = ttk.Checkbutton(
                    self.biotic_sub_frame,
                    text=opt.replace("Biotic ", ""),
                    variable=self.biotic_vars[opt],
                    command=self.update_preview_from_ui
                )
                cb.grid(row=idx // 4, column=idx % 4, sticky=tk.W, padx=10, pady=4)
                
            custom_frame = ttk.Frame(self.editor_content_frame)
            custom_frame.pack(fill=tk.X, anchor=tk.W, pady=5)
            ttk.Label(custom_frame, text="Or Custom:").pack(side=tk.LEFT, padx=(10, 5))
            
            entry = tk.Entry(
                custom_frame,
                textvariable=self.custom_biotic,
                bg=self.bg_card_inner,
                fg=self.fg_dark,
                insertbackground=self.fg_dark,
                relief="flat",
                width=30,
                highlightbackground=self.border_color,
                highlightcolor=self.accent_blue,
                highlightthickness=1
            )
            entry.pack(side=tk.LEFT, padx=5, ipady=3)
            self.custom_biotic.trace_add("write", lambda *args: self.handle_custom_biotic())
            
        elif self.active_edit_field == 3:
            # Species List
            self.species_sub_frame = ttk.Frame(self.editor_content_frame, padding=5, style="Inner.TFrame")
            self.species_sub_frame.pack(fill=tk.X, anchor=tk.W, pady=5)
            
            for idx, opt in enumerate(self.species_options):
                display_name = opt.split("_")[0] # Short name
                cb = ttk.Checkbutton(
                    self.species_sub_frame,
                    text=display_name,
                    variable=self.species_vars[opt],
                    command=self.update_preview_from_ui
                )
                cb.grid(row=idx // 3, column=idx % 3, sticky=tk.W, padx=10, pady=4)
                
            custom_frame = ttk.Frame(self.editor_content_frame)
            custom_frame.pack(fill=tk.X, anchor=tk.W, pady=5)
            ttk.Label(custom_frame, text="Or Custom Species:").pack(side=tk.LEFT, padx=(10, 5))
            
            entry = tk.Entry(
                custom_frame,
                textvariable=self.custom_species,
                bg=self.bg_card_inner,
                fg=self.fg_dark,
                insertbackground=self.fg_dark,
                relief="flat",
                width=30,
                highlightbackground=self.border_color,
                highlightcolor=self.accent_blue,
                highlightthickness=1
            )
            entry.pack(side=tk.LEFT, padx=5, ipady=3)
            self.custom_species.trace_add("write", lambda *args: self.update_preview_from_ui())
            
        elif self.active_edit_field == 4:
            # Noise Env (presets: Noisy, Overlap, Quiet, NA)
            presets_inner = ttk.Frame(self.editor_content_frame, padding=5, style="Inner.TFrame")
            presets_inner.pack(fill=tk.X, anchor=tk.W, pady=5)
            
            for opt in ["Noisy", "Overlap", "Quiet", "NA"]:
                rb = ttk.Radiobutton(
                    presets_inner,
                    text=opt,
                    variable=self.noise_preset,
                    value=opt,
                    command=self.on_preset_select
                )
                rb.pack(side=tk.LEFT, padx=15, pady=2)
                
            custom_frame = ttk.Frame(self.editor_content_frame)
            custom_frame.pack(fill=tk.X, anchor=tk.W, pady=5)
            ttk.Label(custom_frame, text="Or Custom Noise:").pack(side=tk.LEFT, padx=(10, 5))
            
            entry = tk.Entry(
                custom_frame,
                textvariable=self.custom_noise,
                bg=self.bg_card_inner,
                fg=self.fg_dark,
                insertbackground=self.fg_dark,
                relief="flat",
                width=30,
                highlightbackground=self.border_color,
                highlightcolor=self.accent_blue,
                highlightthickness=1
            )
            entry.pack(side=tk.LEFT, padx=5, ipady=3)
            self.custom_noise.trace_add("write", lambda *args: self.on_custom_type())
            
        elif self.active_edit_field == 5:
            # Notes
            notes_frame = ttk.Frame(self.editor_content_frame)
            notes_frame.pack(fill=tk.X, anchor=tk.W, pady=5)
            ttk.Label(notes_frame, text="Enter Notes:").pack(anchor=tk.W, padx=10, pady=2)
            
            entry = tk.Entry(
                notes_frame,
                textvariable=self.notes_var,
                bg=self.bg_card_inner,
                fg=self.fg_dark,
                insertbackground=self.fg_dark,
                relief="flat",
                highlightbackground=self.border_color,
                highlightcolor=self.accent_blue,
                highlightthickness=1
            )
            entry.pack(fill=tk.X, padx=10, pady=5, ipady=4)
            self.notes_var.trace_add("write", lambda *args: self.update_preview_from_ui())

    def toggle_abiotic_controls(self):
        if hasattr(self, 'loading_file') and self.loading_file:
            return
        if self.abiotic_mode.get() == "Abiotic_":
            # Clear options
            for opt in self.abiotic_options:
                self.abiotic_vars[opt].set(False)
        else:
            for opt in self.abiotic_options:
                self.abiotic_vars[opt].set(False)
            self.custom_abiotic.set("")
        self.update_preview_from_ui()
        
    def handle_custom_abiotic(self):
        if hasattr(self, 'loading_file') and self.loading_file:
            return
        if self.custom_abiotic.get().strip():
            self.abiotic_mode.set("Abiotic_")
        self.update_preview_from_ui()

    def toggle_biotic_controls(self):
        if hasattr(self, 'loading_file') and self.loading_file:
            return
        if self.biotic_mode.get() == "Biotic_":
            for opt in self.biotic_options:
                self.biotic_vars[opt].set(False)
        else:
            for opt in self.biotic_options:
                self.biotic_vars[opt].set(False)
            self.custom_biotic.set("")
        self.update_preview_from_ui()
        
    def handle_custom_biotic(self):
        if hasattr(self, 'loading_file') and self.loading_file:
            return
        if self.custom_biotic.get().strip():
            self.biotic_mode.set("Biotic_")
        self.update_preview_from_ui()

    def load_active_field_to_ui(self):
        if not self.file_rows:
            return
            
        annotation_val = self.file_rows[0][self.annotation_idx]
        parts = self.parse_annotation(annotation_val)
        field_val = parts[self.active_edit_field]
        
        self.loading_file = True
        
        if self.active_edit_field == 0:
            self.target_var.set(field_val if field_val in ["Target", "Not-Target"] else "Target")
            
        elif self.active_edit_field == 1:
            if field_val.startswith("Abiotic_"):
                self.abiotic_mode.set("Abiotic_")
                content = field_val[len("Abiotic_"):]
                selected_opts = [o.strip() for o in content.split("_") if o.strip()]
                for opt in self.abiotic_options:
                    self.abiotic_vars[opt].set(opt in selected_opts)
                custom_opts = [o for o in selected_opts if o not in self.abiotic_options]
                self.custom_abiotic.set("_".join(custom_opts))
            else:
                self.abiotic_mode.set("NA")
                for opt in self.abiotic_options:
                    self.abiotic_vars[opt].set(False)
                self.custom_abiotic.set("")
                
        elif self.active_edit_field == 2:
            if field_val.startswith("Biotic_"):
                self.biotic_mode.set("Biotic_")
                content = field_val[len("Biotic_"):]
                selected_opts = [o.strip() for o in content.split("_") if o.strip()]
                for opt in self.biotic_options:
                    self.biotic_vars[opt].set(opt in selected_opts)
                custom_opts = [o for o in selected_opts if o not in self.biotic_options]
                self.custom_biotic.set("_".join(custom_opts))
            else:
                self.biotic_mode.set("NA")
                for opt in self.biotic_options:
                    self.biotic_vars[opt].set(False)
                self.custom_biotic.set("")
                
        elif self.active_edit_field == 3:
            selected_opts = [o.strip() for o in field_val.split("_") if o.strip()]
            for opt in self.species_options:
                self.species_vars[opt].set(opt in selected_opts)
            custom_opts = [o for o in selected_opts if o not in self.species_options and o != "NA"]
            self.custom_species.set("_".join(custom_opts))
            
        elif self.active_edit_field == 4:
            if field_val in ["Noisy", "Overlap", "Quiet", "NA"]:
                self.noise_preset.set(field_val)
                self.custom_noise.set("")
            else:
                self.noise_preset.set("")
                self.custom_noise.set(field_val)
                
        elif self.active_edit_field == 5:
            self.notes_var.set(field_val if field_val != "NA" else "")
            
        self.loading_file = False

    def get_active_field_value_from_ui(self):
        if self.active_edit_field == 0:
            return self.target_var.get()
            
        elif self.active_edit_field == 1:
            if self.abiotic_mode.get() == "Abiotic_":
                selected = [opt for opt in self.abiotic_options if self.abiotic_vars[opt].get()]
                custom = self.custom_abiotic.get().strip()
                if custom:
                    selected.append(custom)
                if selected:
                    return f"Abiotic_{'_'.join(selected)}"
                else:
                    return "Abiotic_"
            else:
                return "NA"
                
        elif self.active_edit_field == 2:
            if self.biotic_mode.get() == "Biotic_":
                selected = [opt for opt in self.biotic_options if self.biotic_vars[opt].get()]
                custom = self.custom_biotic.get().strip()
                if custom:
                    selected.append(custom)
                if selected:
                    return f"Biotic_{'_'.join(selected)}"
                else:
                    return "Biotic_"
            else:
                return "NA"
                
        elif self.active_edit_field == 3:
            selected = [opt for opt in self.species_options if self.species_vars[opt].get()]
            custom = self.custom_species.get().strip()
            if custom:
                selected.append(custom)
            if selected:
                return "_".join(selected)
            else:
                return "NA"
                
        elif self.active_edit_field == 4:
            preset = self.noise_preset.get()
            custom = self.custom_noise.get().strip()
            if custom:
                return custom
            elif preset:
                return preset
            else:
                return "NA"
                
        elif self.active_edit_field == 5:
            notes = self.notes_var.get().strip()
            return notes if notes else "NA"
            
        return "NA"

    def update_preview_from_ui(self):
        if not self.file_rows:
            self.update_preview("")
            return
            
        cols = self.file_rows[0]
        annotation_val = cols[self.annotation_idx] if self.annotation_idx < len(cols) else ""
        parts = self.parse_annotation(annotation_val)
        
        # Replace the active field
        new_val = self.get_active_field_value_from_ui()
        parts[self.active_edit_field] = new_val
        new_annotation = self.build_annotation(parts)
        
        # Update both rows in memory
        self.update_all_rows_in_memory(new_val)
        self.update_preview(new_annotation)

    def update_all_rows_in_memory(self, new_val):
        if hasattr(self, 'loading_file') and self.loading_file:
            return
            
        modified = False
        for cols in self.file_rows:
            annotation_val = cols[self.annotation_idx] if self.annotation_idx < len(cols) else ""
            parts = self.parse_annotation(annotation_val)
            if parts[self.active_edit_field] != new_val:
                parts[self.active_edit_field] = new_val
                cols[self.annotation_idx] = self.build_annotation(parts)
                modified = True
                
        if modified:
            self.mark_file_dirty()

    def update_preview(self, text):
        self.preview_text.configure(state=tk.NORMAL)
        self.preview_text.delete("1.0", tk.END)
        self.preview_text.insert("1.0", text)
        self.preview_text.configure(state=tk.DISABLED)
        
        # Update breakdown chart in real-time
        if text:
            self.update_breakdown_display(text)

    def update_breakdown_display(self, annotation_val):
        parts = self.parse_annotation(annotation_val)
        
        # Clean target status
        target_val = parts[0]
        if target_val == "Target":
            self.row_values[0].configure(text="🎯 Target", foreground=self.accent_green)
        elif target_val == "Not-Target":
            self.row_values[0].configure(text="❌ Not-Target", foreground=self.accent_red)
        else:
            self.row_values[0].configure(text=target_val, foreground=self.fg_dark)
            
        # Clean Abiotic sources
        abiotic_raw = parts[1]
        if abiotic_raw.startswith("Abiotic_"):
            abiotic_val = abiotic_raw[len("Abiotic_") :].replace("_", ", ")
            if not abiotic_val:
                abiotic_val = "Empty Abiotic_"
        else:
            abiotic_val = abiotic_raw
        self.row_values[1].configure(text=abiotic_val if abiotic_val != "NA" else "—")
        
        # Clean Biotic sources
        biotic_raw = parts[2]
        if biotic_raw.startswith("Biotic_"):
            biotic_val = biotic_raw[len("Biotic_") :].replace("_", ", ")
            if not biotic_val:
                biotic_val = "Empty Biotic_"
        else:
            biotic_val = biotic_raw
        self.row_values[2].configure(text=biotic_val if biotic_val != "NA" else "—")
        
        # Clean Species list
        species_raw = parts[3]
        species_val = species_raw.replace("_", ", ")
        self.row_values[3].configure(text=species_val if species_val != "NA" else "—")
        
        # Noise Environment (Highlighted row)
        noise_val = parts[4]
        if noise_val == "Noisy":
            noise_text = "🔊 Noisy"
        elif noise_val == "Overlap":
            noise_text = "⚠️ Overlap"
        elif noise_val == "Quiet":
            noise_text = "🔇 Quiet"
        else:
            noise_text = f"⚙️ {noise_val}"
        self.row_values[4].configure(text=noise_text, foreground=self.accent_blue)
        
        # Notes
        notes_val = parts[5]
        self.row_values[5].configure(text=notes_val if notes_val != "NA" else "—")

    def apply_to_all_rows(self):
        self.update_preview_from_ui()
        self.save_current_file()

    def apply_row_shortcut(self, event=None):
        self.apply_to_all_rows()

    def space_shortcut(self, event=None):
        focus_widget = self.root.focus_get()
        if isinstance(focus_widget, (tk.Entry, tk.Text)):
            return # Let normal text input happen (insert space)
            
        if hasattr(self, 'play_process') and self.play_process:
            self.stop_audio()
        else:
            self.play_audio()
        return "break" # prevent default widget select action

    def num_shortcut(self, field_idx):
        focus_widget = self.root.focus_get()
        if isinstance(focus_widget, (tk.Entry, tk.Text)):
            return # Let normal text input happen (typing numbers)
            
        self.switch_edit_field(field_idx)
        return "break" # prevent default widget action

    def handle_click_outside(self, event):
        widget = event.widget
        if not isinstance(widget, (tk.Entry, tk.Text, tk.Listbox)):
            self.root.focus_set()

    # --- Save & Save States ---
    def save_current_file(self):
        if not self.current_file_path or not self.file_rows:
            return
            
        try:
            # Reconstruct the file content
            new_lines = []
            # Header line
            new_lines.append("\t".join(self.file_headers) + "\n")
            
            # Data lines
            for cols in self.file_rows:
                new_lines.append("\t".join(cols) + "\n")
                
            with open(self.current_file_path, "w", encoding="utf-8") as f:
                f.writelines(new_lines)
                
            self.mark_file_clean()
            # Update annotation cache and refresh listbox colors
            if self.annotation_idx != -1:
                self.file_annotations[self.current_file_path] = [
                    cols[self.annotation_idx] for cols in self.file_rows if len(cols) > self.annotation_idx
                ]
            self.refresh_listbox_item_colors()
            
            self.update_status_bar(f"Successfully saved: {os.path.basename(self.current_file_path)}")
        except Exception as e:
            self.update_status_bar(f"Error saving file: {e}", is_error=True)

    def save_shortcut(self, event=None):
        self.save_current_file()

    def prompt_unsaved_changes(self):
        """
        Prompts the user about unsaved changes if they exist.
        If auto-save is enabled, saves changes and returns True.
        Returns True if safe to transition, False if cancelled.
        """
        if not self.file_changed:
            return True
            
        if self.auto_save_var.get():
            self.save_current_file()
            return True
            
        # Ask explicit user confirmation
        answer = messagebox.askyesnocancel(
            "Unsaved Changes",
            f"File '{os.path.basename(self.current_file_path)}' has unsaved changes.\nDo you want to save them before proceeding?",
            icon="warning"
        )
        
        if answer is True: # Yes
            self.save_current_file()
            return True
        elif answer is False: # No (discard)
            return True
        else: # Cancel
            return False

    # --- Status and visual elements updates ---
    def mark_file_dirty(self):
        self.file_changed = True
        self.status_light.configure(fg=self.accent_red)
        self.status_text.configure(text="Modified (Unsaved)")

    def mark_file_clean(self):
        self.file_changed = False
        self.status_light.configure(fg=self.accent_green)
        self.status_text.configure(text="Saved")

    def update_status_bar(self, text, is_error=False):
        # Log to console or status line
        if is_error:
            messagebox.showerror("Error", text)
        print(f"[{'ERROR' if is_error else 'INFO'}] {text}")

    # --- Helper methods ---
    def parse_annotation(self, annotation_str):
        if not annotation_str or not annotation_str.strip():
            return ["NA"] * 6
            
        parts = [p.strip() for p in annotation_str.split(",")]
        if len(parts) < 6:
            parts += ["NA"] * (6 - len(parts))
        elif len(parts) > 6:
            parts[5] = ", ".join(parts[5:])
            parts = parts[:6]
            
        return parts

    def build_annotation(self, parts):
        return ", ".join(parts)

    def get_file_prefix(self, filename):
        name = filename
        for suffix in [".Table.1.selections.txt", ".selections.txt", ".txt"]:
            if name.endswith(suffix):
                return name[:-len(suffix)]
        return os.path.splitext(name)[0]


if __name__ == "__main__":
    root = tk.Tk()
    
    # Enable dark background on Windows title bar if supported
    try:
        import ctypes
        myappid = 'google.deepmind.annotation_noise_editor.1.0'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except:
        pass
        
    app = AnnotationEditorApp(root)
    
    # Handle closing window
    def on_closing():
        app.stop_audio()
        if app.prompt_unsaved_changes():
            root.destroy()
            
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()
