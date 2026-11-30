#!/usr/bin/env python3
import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import tkinter.scrolledtext as scrolledtext

class AnnotationRuleReplacerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("📝 Annotation Rule Replacer")
        self.root.geometry("900x820")
        self.root.configure(bg="#f5f5f7")

        # Application state
        self.target_dir = tk.StringVar(value=os.path.dirname(os.path.abspath(__file__)))
        self.recurse_subfolders = tk.BooleanVar(value=True)
        
        # Rules list: each rule is a dict: {'condition': str, 'find': str, 'replace': str, 'active': bool}
        self.rules = []

        # Custom Styling
        style = ttk.Style()
        style.theme_use("clam")

        # Base colors (Premium macOS Light Mode palette)
        self.bg_main = "#f5f5f7"       # Light grey background
        self.bg_card = "#ffffff"       # White card background
        self.fg_dark = "#1d1d1f"       # Dark text
        self.fg_muted = "#86868b"      # Muted text
        self.accent_blue = "#007aff"   # macOS Blue
        self.accent_green = "#34c759"  # macOS Green
        self.accent_red = "#ff3b30"    # macOS Red
        self.border_color = "#e5e5ea"  # Subtle borders

        # Configure styles
        style.configure(".", background=self.bg_main, foreground=self.fg_dark)
        style.configure("TFrame", background=self.bg_main)
        style.configure("Card.TFrame", background=self.bg_card)
        style.configure("Card.TLabelframe", background=self.bg_card, borderwidth=1, relief="solid", bordercolor=self.border_color, lightcolor=self.border_color, darkcolor=self.border_color)
        style.configure("Card.TLabelframe.Label", background=self.bg_card, font=("Helvetica Neue", 11, "bold"), foreground=self.fg_dark)
        style.configure("TLabel", background=self.bg_main, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        style.configure("Card.TLabel", background=self.bg_card, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        style.configure("Header.TLabel", background=self.bg_main, font=("Helvetica Neue", 18, "bold"), foreground=self.fg_dark)
        style.configure("Subtitle.TLabel", background=self.bg_main, font=("Helvetica Neue", 11), foreground=self.fg_muted)
        style.configure("TCheckbutton", background=self.bg_card, font=("Helvetica Neue", 10), foreground=self.fg_dark)
        style.configure("TEntry", fieldbackground=self.bg_card, foreground=self.fg_dark, font=("Helvetica Neue", 10))

        # Cursor config
        self.cursor_type = "pointinghand" if self.root.tk.call("tk", "windowingsystem") == "aqua" else "hand2"

        # Build UI layout
        self.create_layout()

        self.log_message("Application initialized. Define your rules and select a folder to begin.")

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

    def create_layout(self):
        # 1. HEADER AREA
        header_frame = ttk.Frame(self.root, padding=(20, 15, 20, 10))
        header_frame.pack(fill=tk.X)
        
        lbl_title = ttk.Label(header_frame, text="Annotation Rule Replacer", style="Header.TLabel")
        lbl_title.pack(anchor=tk.W)
        
        lbl_sub = ttk.Label(
            header_frame, 
            text="Recursively processes Selection tables, modifying the Annotation column with custom rules in a single pass.", 
            style="Subtitle.TLabel"
        )
        lbl_sub.pack(anchor=tk.W, pady=(2, 0))

        # 2. MAIN SCROLLABLE AREA
        main_container = ttk.Frame(self.root, padding=20)
        main_container.pack(fill=tk.BOTH, expand=True)

        # Folder Selection Card
        folder_card = ttk.LabelFrame(main_container, text=" 1. Select Target Folder ", padding=12, style="Card.TLabelframe")
        folder_card.pack(fill=tk.X, pady=(0, 15))

        lbl_dir = ttk.Label(folder_card, text="Folder Path:", style="Card.TLabel")
        lbl_dir.pack(side=tk.LEFT, padx=(0, 10))

        self.entry_dir = ttk.Entry(folder_card, textvariable=self.target_dir, font=("Helvetica Neue", 10))
        self.entry_dir.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        btn_browse = tk.Label(
            folder_card,
            text="Browse...",
            bg=self.accent_blue,
            fg="white",
            font=("Helvetica Neue", 10, "bold"),
            padx=12,
            pady=5,
            cursor=self.cursor_type,
            relief="flat"
        )
        btn_browse.pack(side=tk.LEFT)
        btn_browse.bind("<Button-1>", lambda e: self.browse_folder())
        btn_browse.bind("<Enter>", lambda e: btn_browse.configure(bg="#0056b3"))
        btn_browse.bind("<Leave>", lambda e: btn_browse.configure(bg=self.accent_blue))

        chk_recurse = ttk.Checkbutton(
            folder_card,
            text="Search Subfolders (Recursive)",
            variable=self.recurse_subfolders,
            style="TCheckbutton"
        )
        chk_recurse.pack(side=tk.LEFT, padx=(15, 0))

        # Rule Builder & List Card
        rules_card = ttk.LabelFrame(main_container, text=" 2. Replacement Rules (Executed in Order) ", padding=12, style="Card.TLabelframe")
        rules_card.pack(fill=tk.BOTH, expand=True, pady=(0, 15))

        # Input fields for Rule Builder
        builder_frame = ttk.Frame(rules_card, style="Card.TFrame")
        builder_frame.pack(fill=tk.X, pady=(0, 10))

        # Grid config for inputs
        builder_frame.columnconfigure(0, weight=1)
        builder_frame.columnconfigure(1, weight=1)
        builder_frame.columnconfigure(2, weight=1)
        builder_frame.columnconfigure(3, weight=1)

        # Inputs
        lbl_cond = ttk.Label(builder_frame, text="If Condition (Optional):", style="Card.TLabel")
        lbl_cond.grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        
        cond_subframe = ttk.Frame(builder_frame, style="Card.TFrame")
        cond_subframe.grid(row=1, column=0, sticky=tk.EW, padx=5, pady=2)
        
        self.entry_cond = ttk.Entry(cond_subframe, font=("Helvetica Neue", 10))
        self.entry_cond.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        self.invert_cond = tk.BooleanVar(value=False)
        self.chk_invert = ttk.Checkbutton(cond_subframe, text="NOT", variable=self.invert_cond, style="TCheckbutton")
        self.chk_invert.pack(side=tk.RIGHT)
        
        lbl_find = ttk.Label(builder_frame, text="Find (Source Tag/Value):", style="Card.TLabel")
        lbl_find.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)
        self.entry_find = ttk.Entry(builder_frame, font=("Helvetica Neue", 10))
        self.entry_find.grid(row=1, column=1, sticky=tk.EW, padx=5, pady=2)

        lbl_replace = ttk.Label(builder_frame, text="Replace with (Destination):", style="Card.TLabel")
        lbl_replace.grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
        self.entry_replace = ttk.Entry(builder_frame, font=("Helvetica Neue", 10))
        self.entry_replace.grid(row=1, column=2, sticky=tk.EW, padx=5, pady=2)

        lbl_field = ttk.Label(builder_frame, text="Search/Replace In Field:", style="Card.TLabel")
        lbl_field.grid(row=0, column=3, sticky=tk.W, padx=5, pady=2)
        self.combo_field = ttk.Combobox(
            builder_frame, 
            values=[
                "All Fields", 
                "Target/Not-Target (Field 1)", 
                "Abiotic (Field 2)", 
                "Biotic (Field 3)", 
                "Species (Field 4)", 
                "Noise (Field 5)", 
                "Notes (Field 6)"
            ], 
            state="readonly",
            font=("Helvetica Neue", 10)
        )
        self.combo_field.set("All Fields")
        self.combo_field.grid(row=1, column=3, sticky=tk.EW, padx=5, pady=2)

        self.rule_case_sensitive = tk.BooleanVar(value=False)
        self.chk_case = ttk.Checkbutton(builder_frame, text="Case Sensitive", variable=self.rule_case_sensitive, style="TCheckbutton")
        self.chk_case.grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)

        # Add Rule Button Row
        btn_add_frame = ttk.Frame(rules_card, style="Card.TFrame")
        btn_add_frame.pack(fill=tk.X, pady=(5, 10))

        btn_add = tk.Label(
            btn_add_frame,
            text="＋ Add Rule",
            bg=self.accent_blue,
            fg="white",
            font=("Helvetica Neue", 10, "bold"),
            padx=15,
            pady=6,
            cursor=self.cursor_type,
            relief="flat"
        )
        btn_add.pack(side=tk.RIGHT)
        btn_add.bind("<Button-1>", lambda e: self.add_rule_from_ui())
        btn_add.bind("<Enter>", lambda e: btn_add.configure(bg="#0056b3"))
        btn_add.bind("<Leave>", lambda e: btn_add.configure(bg=self.accent_blue))

        # Monkey Quick Action Button
        btn_monkey = tk.Label(
            btn_add_frame,
            text="🐒 If No Monkey ➔ Not-Target",
            bg=self.accent_blue,
            fg="white",
            font=("Helvetica Neue", 10, "bold"),
            padx=15,
            pady=6,
            cursor=self.cursor_type,
            relief="flat"
        )
        btn_monkey.pack(side=tk.LEFT)
        btn_monkey.bind("<Button-1>", lambda e: self.add_no_monkey_rules())
        btn_monkey.bind("<Enter>", lambda e: btn_monkey.configure(bg="#0056b3"))
        btn_monkey.bind("<Leave>", lambda e: btn_monkey.configure(bg=self.accent_blue))

        # Human Quick Action Button
        btn_human = tk.Label(
            btn_add_frame,
            text="👤 Biotic Human Preset",
            bg=self.accent_blue,
            fg="white",
            font=("Helvetica Neue", 10, "bold"),
            padx=15,
            pady=6,
            cursor=self.cursor_type,
            relief="flat"
        )
        btn_human.pack(side=tk.LEFT, padx=(10, 0))
        btn_human.bind("<Button-1>", lambda e: self.add_human_rules())
        btn_human.bind("<Enter>", lambda e: btn_human.configure(bg="#0056b3"))
        btn_human.bind("<Leave>", lambda e: btn_human.configure(bg=self.accent_blue))

        # Gibbon Quick Action Button
        btn_biotic_gibbon = tk.Label(
            btn_add_frame,
            text="🐒 Biotic Gibbon Preset",
            bg=self.accent_blue,
            fg="white",
            font=("Helvetica Neue", 10, "bold"),
            padx=15,
            pady=6,
            cursor=self.cursor_type,
            relief="flat"
        )
        btn_biotic_gibbon.pack(side=tk.LEFT, padx=(10, 0))
        btn_biotic_gibbon.bind("<Button-1>", lambda e: self.add_biotic_gibbon_rules())
        btn_biotic_gibbon.bind("<Enter>", lambda e: btn_biotic_gibbon.configure(bg="#0056b3"))
        btn_biotic_gibbon.bind("<Leave>", lambda e: btn_biotic_gibbon.configure(bg=self.accent_blue))

        # Muntjac Quick Action Button
        btn_biotic_muntjac = tk.Label(
            btn_add_frame,
            text="🦌 Biotic Muntjac Preset",
            bg=self.accent_blue,
            fg="white",
            font=("Helvetica Neue", 10, "bold"),
            padx=15,
            pady=6,
            cursor=self.cursor_type,
            relief="flat"
        )
        btn_biotic_muntjac.pack(side=tk.LEFT, padx=(10, 0))
        btn_biotic_muntjac.bind("<Button-1>", lambda e: self.add_biotic_muntjac_rules())
        btn_biotic_muntjac.bind("<Enter>", lambda e: btn_biotic_muntjac.configure(bg="#0056b3"))
        btn_biotic_muntjac.bind("<Leave>", lambda e: btn_biotic_muntjac.configure(bg=self.accent_blue))

        # Insect Quick Action Button
        btn_biotic_insect = tk.Label(
            btn_add_frame,
            text="🐛 Biotic Insect Preset",
            bg=self.accent_blue,
            fg="white",
            font=("Helvetica Neue", 10, "bold"),
            padx=15,
            pady=6,
            cursor=self.cursor_type,
            relief="flat"
        )
        btn_biotic_insect.pack(side=tk.LEFT, padx=(10, 0))
        btn_biotic_insect.bind("<Button-1>", lambda e: self.add_biotic_insect_rules())
        btn_biotic_insect.bind("<Enter>", lambda e: btn_biotic_insect.configure(bg="#0056b3"))
        btn_biotic_insect.bind("<Leave>", lambda e: btn_biotic_insect.configure(bg=self.accent_blue))

        # Rules List View (Treeview)
        list_container = ttk.Frame(rules_card, style="Card.TFrame")
        list_container.pack(fill=tk.BOTH, expand=True)

        columns = ("active", "case", "field", "condition", "find", "replace")
        self.tree = ttk.Treeview(list_container, columns=columns, show="headings", height=6)
        
        # Headings & Column Layout
        self.tree.heading("active", text="Status")
        self.tree.heading("case", text="Match Case")
        self.tree.heading("field", text="Field Scope")
        self.tree.heading("condition", text="If Condition")
        self.tree.heading("find", text="Find Value")
        self.tree.heading("replace", text="Replace With")

        self.tree.column("active", width=60, anchor=tk.CENTER)
        self.tree.column("case", width=90, anchor=tk.CENTER)
        self.tree.column("field", width=150, anchor=tk.W)
        self.tree.column("condition", width=170, anchor=tk.W)
        self.tree.column("find", width=150, anchor=tk.W)
        self.tree.column("replace", width=150, anchor=tk.W)

        # Scrollbar
        rules_scroll = ttk.Scrollbar(list_container, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=rules_scroll.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        rules_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Control Buttons Sidebar for Rules
        ctrl_frame = ttk.Frame(list_container, style="Card.TFrame", padding=(10, 0, 0, 0))
        ctrl_frame.pack(side=tk.RIGHT, fill=tk.Y)

        btn_toggle = tk.Label(ctrl_frame, text="Toggle Active", bg=self.bg_main, fg=self.fg_dark, font=("Helvetica Neue", 9, "bold"), bd=1, relief="solid", highlightbackground=self.border_color, padx=10, pady=5, cursor=self.cursor_type)
        btn_toggle.pack(fill=tk.X, pady=2)
        btn_toggle.bind("<Button-1>", lambda e: self.toggle_selected_rule())

        btn_up = tk.Label(ctrl_frame, text="▲ Move Up", bg=self.bg_main, fg=self.fg_dark, font=("Helvetica Neue", 9, "bold"), bd=1, relief="solid", highlightbackground=self.border_color, padx=10, pady=5, cursor=self.cursor_type)
        btn_up.pack(fill=tk.X, pady=2)
        btn_up.bind("<Button-1>", lambda e: self.move_rule(-1))

        btn_down = tk.Label(ctrl_frame, text="▼ Move Down", bg=self.bg_main, fg=self.fg_dark, font=("Helvetica Neue", 9, "bold"), bd=1, relief="solid", highlightbackground=self.border_color, padx=10, pady=5, cursor=self.cursor_type)
        btn_down.pack(fill=tk.X, pady=2)
        btn_down.bind("<Button-1>", lambda e: self.move_rule(1))

        btn_delete = tk.Label(ctrl_frame, text="🗑 Delete", bg=self.accent_red, fg="white", font=("Helvetica Neue", 9, "bold"), padx=10, pady=5, cursor=self.cursor_type)
        btn_delete.pack(fill=tk.X, pady=(10, 2))
        btn_delete.bind("<Button-1>", lambda e: self.delete_selected_rule())
        btn_delete.bind("<Enter>", lambda e: btn_delete.configure(bg="#cc2920"))
        btn_delete.bind("<Leave>", lambda e: btn_delete.configure(bg=self.accent_red))

        btn_delete_all = tk.Label(ctrl_frame, text="💥 Remove All", bg=self.accent_red, fg="white", font=("Helvetica Neue", 9, "bold"), padx=10, pady=5, cursor=self.cursor_type)
        btn_delete_all.pack(fill=tk.X, pady=2)
        btn_delete_all.bind("<Button-1>", lambda e: self.delete_all_rules())
        btn_delete_all.bind("<Enter>", lambda e: btn_delete_all.configure(bg="#cc2920"))
        btn_delete_all.bind("<Leave>", lambda e: btn_delete_all.configure(bg=self.accent_red))

        # Bottom Action / Execute Buttons - Top Row
        btn_container_top = ttk.Frame(main_container, style="Card.TFrame")
        btn_container_top.pack(fill=tk.X, pady=(15, 0))
        btn_container_top.columnconfigure(0, weight=1)
        btn_container_top.columnconfigure(1, weight=1)
        btn_container_top.columnconfigure(2, weight=1)
        
        self.btn_run = tk.Label(
            btn_container_top,
            text="⚡ Run Replacements on Folder",
            bg=self.accent_green,
            fg="white",
            font=("Helvetica Neue", 11, "bold"),
            padx=20,
            pady=10,
            cursor=self.cursor_type,
            relief="flat"
        )
        self.btn_run.grid(row=0, column=0, sticky=tk.EW, padx=(0, 4))
        self.btn_run.bind("<Button-1>", lambda e: self.run_replacements())
        self.btn_run.bind("<Enter>", lambda e: self.btn_run.configure(bg="#2cb84e"))
        self.btn_run.bind("<Leave>", lambda e: self.btn_run.configure(bg=self.accent_green))
 
        self.btn_trim = tk.Label(
            btn_container_top,
            text="✂️ Trim Underscores on Folder",
            bg="#e67e22",
            fg="white",
            font=("Helvetica Neue", 11, "bold"),
            padx=20,
            pady=10,
            cursor=self.cursor_type,
            relief="flat"
        )
        self.btn_trim.grid(row=0, column=1, sticky=tk.EW, padx=(4, 4))
        self.btn_trim.bind("<Button-1>", lambda e: self.run_trim_underscores())
        self.btn_trim.bind("<Enter>", lambda e: self.btn_trim.configure(bg="#d35400"))
        self.btn_trim.bind("<Leave>", lambda e: self.btn_trim.configure(bg="#e67e22"))
 
        self.btn_consistency = tk.Label(
            btn_container_top,
            text="⚖️ Check Row Consistency",
            bg="#9b59b6",
            fg="white",
            font=("Helvetica Neue", 11, "bold"),
            padx=20,
            pady=10,
            cursor=self.cursor_type,
            relief="flat"
        )
        self.btn_consistency.grid(row=0, column=2, sticky=tk.EW, padx=(4, 0))
        self.btn_consistency.bind("<Button-1>", lambda e: self.check_row_consistency())
        self.btn_consistency.bind("<Enter>", lambda e: self.btn_consistency.configure(bg="#8e44ad"))
        self.btn_consistency.bind("<Leave>", lambda e: self.btn_consistency.configure(bg="#9b59b6"))

        # Bottom Action / Execute Buttons - Bottom Row
        btn_container_bottom = ttk.Frame(main_container, style="Card.TFrame")
        btn_container_bottom.pack(fill=tk.X, pady=(8, 0))
        btn_container_bottom.columnconfigure(0, weight=1)
        btn_container_bottom.columnconfigure(1, weight=1)
        btn_container_bottom.columnconfigure(2, weight=1)

        self.btn_sync_species = tk.Label(
            btn_container_bottom,
            text="🐒 Sync & Check Species",
            bg="#3498db",
            fg="white",
            font=("Helvetica Neue", 11, "bold"),
            padx=20,
            pady=10,
            cursor=self.cursor_type,
            relief="flat"
        )
        self.btn_sync_species.grid(row=0, column=0, sticky=tk.EW, padx=(0, 4))
        self.btn_sync_species.bind("<Button-1>", lambda e: self.sync_and_check_species())
        self.btn_sync_species.bind("<Enter>", lambda e: self.btn_sync_species.configure(bg="#2980b9"))
        self.btn_sync_species.bind("<Leave>", lambda e: self.btn_sync_species.configure(bg="#3498db"))

        self.btn_monkey_biotic = tk.Label(
            btn_container_bottom,
            text="⚡ Fix Monkey vs Biotic Mammal",
            bg="#1abc9c",
            fg="white",
            font=("Helvetica Neue", 11, "bold"),
            padx=20,
            pady=10,
            cursor=self.cursor_type,
            relief="flat"
        )
        self.btn_monkey_biotic.grid(row=0, column=1, sticky=tk.EW, padx=(4, 4))
        self.btn_monkey_biotic.bind("<Button-1>", lambda e: self.check_monkey_biotic_consistency())
        self.btn_monkey_biotic.bind("<Enter>", lambda e: self.btn_monkey_biotic.configure(bg="#16a085"))
        self.btn_monkey_biotic.bind("<Leave>", lambda e: self.btn_monkey_biotic.configure(bg="#1abc9c"))

        self.btn_check_dir_targets = tk.Label(
            btn_container_bottom,
            text="🔍 Check Folder Target Mismatches",
            bg="#f1c40f",
            fg=self.fg_dark,
            font=("Helvetica Neue", 11, "bold"),
            padx=20,
            pady=10,
            cursor=self.cursor_type,
            relief="flat"
        )
        self.btn_check_dir_targets.grid(row=0, column=2, sticky=tk.EW, padx=(4, 0))
        self.btn_check_dir_targets.bind("<Button-1>", lambda e: self.check_directory_targets())
        self.btn_check_dir_targets.bind("<Enter>", lambda e: self.btn_check_dir_targets.configure(bg="#f39c12"))
        self.btn_check_dir_targets.bind("<Leave>", lambda e: self.btn_check_dir_targets.configure(bg="#f1c40f"))

        self.btn_check_monkey_target = tk.Label(
            btn_container_bottom,
            text="🔍 Check Monkey vs Target",
            bg="#34495e",
            fg="white",
            font=("Helvetica Neue", 11, "bold"),
            padx=20,
            pady=10,
            cursor=self.cursor_type,
            relief="flat"
        )
        self.btn_check_monkey_target.grid(row=1, column=0, columnspan=3, sticky=tk.EW, pady=(8, 0))
        self.btn_check_monkey_target.bind("<Button-1>", lambda e: self.check_monkey_target_consistency())
        self.btn_check_monkey_target.bind("<Enter>", lambda e: self.btn_check_monkey_target.configure(bg="#2c3e50"))
        self.btn_check_monkey_target.bind("<Leave>", lambda e: self.btn_check_monkey_target.configure(bg="#34495e"))

        self.btn_check_extra_fields = tk.Label(
            btn_container_bottom,
            text="🔍 Check Annotation Fields (== 6)",
            bg="#d35400",
            fg="white",
            font=("Helvetica Neue", 11, "bold"),
            padx=20,
            pady=10,
            cursor=self.cursor_type,
            relief="flat"
        )
        self.btn_check_extra_fields.grid(row=2, column=0, columnspan=3, sticky=tk.EW, pady=(8, 0))
        self.btn_check_extra_fields.bind("<Button-1>", lambda e: self.check_extra_annotation_fields())
        self.btn_check_extra_fields.bind("<Enter>", lambda e: self.btn_check_extra_fields.configure(bg="#e67e22"))
        self.btn_check_extra_fields.bind("<Leave>", lambda e: self.btn_check_extra_fields.configure(bg="#d35400"))

        self.btn_fix_monkey_target = tk.Label(
            btn_container_bottom,
            text="⚡ Fix Monkey vs Target",
            bg="#e74c3c",
            fg="white",
            font=("Helvetica Neue", 11, "bold"),
            padx=20,
            pady=10,
            cursor=self.cursor_type,
            relief="flat"
        )
        self.btn_fix_monkey_target.grid(row=3, column=0, columnspan=3, sticky=tk.EW, pady=(8, 0))
        self.btn_fix_monkey_target.bind("<Button-1>", lambda e: self.fix_monkey_target_consistency())
        self.btn_fix_monkey_target.bind("<Enter>", lambda e: self.btn_fix_monkey_target.configure(bg="#c0392b"))
        self.btn_fix_monkey_target.bind("<Leave>", lambda e: self.btn_fix_monkey_target.configure(bg="#e74c3c"))

        self.btn_check_species_folders = tk.Label(
            btn_container_bottom,
            text="🔍 Check Species Folder Mismatches",
            bg="#9b59b6",
            fg="white",
            font=("Helvetica Neue", 11, "bold"),
            padx=20,
            pady=10,
            cursor=self.cursor_type,
            relief="flat"
        )
        self.btn_check_species_folders.grid(row=4, column=0, columnspan=3, sticky=tk.EW, pady=(8, 0))
        self.btn_check_species_folders.bind("<Button-1>", lambda e: self.check_species_folders_consistency())
        self.btn_check_species_folders.bind("<Enter>", lambda e: self.btn_check_species_folders.configure(bg="#8e44ad"))
        self.btn_check_species_folders.bind("<Leave>", lambda e: self.btn_check_species_folders.configure(bg="#9b59b6"))

        # 3. CONSOLE / LOG AREA
        log_frame = ttk.LabelFrame(self.root, text=" Execution Log ", padding=10, style="Card.TLabelframe")
        log_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=20, pady=(0, 20))

        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            font=("Courier New", 9),
            bg="white",
            fg=self.fg_dark,
            height=12,
            relief="flat",
            borderwidth=1,
            highlightbackground=self.border_color,
            highlightcolor=self.accent_blue,
            highlightthickness=1,
            padx=5,
            pady=5
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def log_message(self, message):
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)

    def browse_folder(self):
        folder = filedialog.askdirectory(initialdir=self.target_dir.get())
        if folder:
            self.target_dir.set(folder)
            self.log_message(f"Selected folder: {folder}")

    def load_default_rules(self):
        # Default rules as requested by user
        default_rules = [
            {'condition': 'Biotic_Biotic Mammal', 'find': 'not-target', 'replace': 'target', 'active': True, 'invert': True, 'field_scope': 'Target/Not-Target (Field 1)', 'case_sensitive': False},
            {'condition': '', 'find': 'Abiotic_Abio', 'replace': 'Abiotic_Abiotic rain', 'active': True, 'invert': False, 'field_scope': 'Abiotic (Field 2)', 'case_sensitive': False},
            {'condition': 'Biotic_Biotic Mammal', 'find': 'target', 'replace': 'not-target', 'active': True, 'invert': False, 'field_scope': 'Target/Not-Target (Field 1)', 'case_sensitive': False}
        ]
        for rule in default_rules:
            self.rules.append(rule)
        self.refresh_treeview()

    def refresh_treeview(self):
        # Clear all items
        for item in self.tree.get_children():
            self.tree.delete(item)
        # Populate
        for idx, rule in enumerate(self.rules):
            status = "Active" if rule['active'] else "Inactive"
            
            if rule.get('type') == 'muntjac_conversion':
                case_display = "No"
                field_display = rule.get('field_scope', 'Biotic & Species')
                cond_display = rule['condition']
                find_display = rule['find']
                replace_display = rule['replace']
            elif rule.get('type') == 'gibbon_conversion':
                case_display = "No"
                field_display = rule.get('field_scope', 'Biotic & Species')
                cond_display = rule['condition']
                find_display = rule['find']
                replace_display = rule['replace']
            elif rule.get('type') == 'human_conversion':
                case_display = "No"
                field_display = rule.get('field_scope', 'Biotic & Species')
                cond_display = rule['condition']
                find_display = rule['find']
                replace_display = rule['replace']
            else:
                cond_display = rule['condition']
                if cond_display:
                    if rule.get('invert', False):
                        cond_display = f"NOT ({cond_display})"
                else:
                    cond_display = "(Always)"
                
                replace_display = rule['replace']
                if not replace_display:
                    replace_display = "(Search Only)"
                    
                field_display = rule.get('field_scope', 'All Fields')
                case_display = "Yes" if rule.get('case_sensitive', False) else "No"
                find_display = rule['find']
            
            self.tree.insert(
                "", 
                tk.END, 
                values=(status, case_display, field_display, cond_display, find_display, replace_display),
                tags=(f"rule_{idx}",)
            )

    def add_rule_from_ui(self):
        cond = self.entry_cond.get().strip()
        find = self.entry_find.get().strip()
        replace = self.entry_replace.get().strip()
        invert = self.invert_cond.get()
        field_scope = self.combo_field.get()
        case_sens = self.rule_case_sensitive.get()

        if not find:
            messagebox.showwarning("Validation Error", "The 'Find' value cannot be empty.")
            return

        rule = {
            'condition': cond,
            'find': find,
            'replace': replace,
            'active': True,
            'invert': invert if cond else False,
            'field_scope': field_scope,
            'case_sensitive': case_sens
        }
            
        self.rules.append(rule)
        self.refresh_treeview()

        # Clear fields
        self.entry_cond.delete(0, tk.END)
        self.entry_find.delete(0, tk.END)
        self.entry_replace.delete(0, tk.END)
        self.invert_cond.set(False)
        self.rule_case_sensitive.set(False)
        
        cond_text = f"NOT '{cond}'" if (cond and invert) else (f"'{cond}'" if cond else "")
        case_text = " (Case Sensitive)" if case_sens else ""
        if replace:
            self.log_message(f"Added Rule: Find '{find}' -> '{replace}'{case_text}" + (f" if {cond_text} is stated" if cond else ""))
        else:
            self.log_message(f"Added Search Rule: Find '{find}'{case_text}" + (f" if {cond_text} is stated" if cond else ""))

    def add_no_monkey_rules(self):
        # Auto-populates rules to change target/not-target to Not-Target if 'monkey' is NOT present
        rule1 = {
            'condition': 'monkey',
            'find': 'target',
            'replace': 'Not-Target',
            'active': True,
            'invert': True,
            'field_scope': 'Target/Not-Target (Field 1)',
            'case_sensitive': False
        }
        rule2 = {
            'condition': 'monkey',
            'find': 'not-target',
            'replace': 'Not-Target',
            'active': True,
            'invert': True,
            'field_scope': 'Target/Not-Target (Field 1)',
            'case_sensitive': False
        }
        self.rules.append(rule1)
        self.rules.append(rule2)
        self.refresh_treeview()
        self.log_message("Added preset rules: Change 'target' and 'not-target' to 'Not-Target' in Target/Not-Target (Field 1) if 'monkey' is absent.")

    def add_human_rules(self):
        # Auto-populates rule to change Biotic Human to Biotic Mammal and add Homo sapiens_human_
        rule = {
            'type': 'human_conversion',
            'condition': 'Biotic Human exists',
            'find': 'Biotic Human',
            'replace': 'Biotic Mammal & Homo sapiens_human_',
            'active': True,
            'invert': False,
            'field_scope': 'Biotic & Species',
            'case_sensitive': False
        }
        self.rules.append(rule)
        self.refresh_treeview()
        self.log_message("Added preset rule: Convert Biotic Human to Biotic Mammal and add Homo sapiens_human_ to Species.")

    def add_biotic_gibbon_rules(self):
        # Auto-populates rule to change Biotic Gibbon to Biotic Mammal and add Hylobates albibarbis_Bornean white-bearded gibbon
        rule = {
            'type': 'gibbon_conversion',
            'condition': 'Biotic Gibbon exists',
            'find': 'Biotic Gibbon',
            'replace': 'Biotic Mammal & Hylobates albibarbis...',
            'active': True,
            'invert': False,
            'field_scope': 'Biotic & Species',
            'case_sensitive': False
        }
        self.rules.append(rule)
        self.refresh_treeview()
        self.log_message("Added preset rule: Convert Biotic Gibbon to Biotic Mammal and add Hylobates albibarbis_Bornean white-bearded gibbon to Species.")

    def add_biotic_muntjac_rules(self):
        # Auto-populates rule to change Biotic Muntjac to Biotic Mammal and add Muntiacus atherodes_Bornean yellow muntjac
        rule = {
            'type': 'muntjac_conversion',
            'condition': 'Biotic Muntjac exists',
            'find': 'Biotic Muntjac',
            'replace': 'Biotic Mammal & Muntiacus atherodes...',
            'active': True,
            'invert': False,
            'field_scope': 'Biotic & Species',
            'case_sensitive': False
        }
        self.rules.append(rule)
        self.refresh_treeview()
        self.log_message("Added preset rule: Convert Biotic Muntjac to Biotic Mammal and add Muntiacus atherodes_Bornean yellow muntjac to Species.")

    def add_biotic_insect_rules(self):
        # Auto-populates rule to check for Biotic Insect and add Unknown insect to Species
        rule = {
            'type': 'insect_conversion',
            'condition': 'Biotic Insect exists',
            'find': 'Biotic Insect',
            'replace': 'Add Unknown insect to Species',
            'active': True,
            'invert': False,
            'field_scope': 'Biotic & Species',
            'case_sensitive': False
        }
        self.rules.append(rule)
        self.refresh_treeview()
        self.log_message("Added preset rule: If Biotic Insect exists, add Unknown insect to Species.")

    def get_field_index(self, scope_str):
        if "Field 1" in scope_str: return 0
        if "Field 2" in scope_str: return 1
        if "Field 3" in scope_str: return 2
        if "Field 4" in scope_str: return 3
        if "Field 5" in scope_str: return 4
        if "Field 6" in scope_str: return 5
        return -1

    def toggle_selected_rule(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Selection Error", "Please select a rule from the table to toggle.")
            return
        
        index = self.tree.index(selected_item[0])
        self.rules[index]['active'] = not self.rules[index]['active']
        self.refresh_treeview()
        status = "Active" if self.rules[index]['active'] else "Inactive"
        self.log_message(f"Toggled rule at row {index + 1} to {status}.")

    def delete_selected_rule(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Selection Error", "Please select a rule from the table to delete.")
            return
        
        index = self.tree.index(selected_item[0])
        removed = self.rules.pop(index)
        self.refresh_treeview()
        self.log_message(f"Deleted rule: Find '{removed.get('find', '')}' -> '{removed.get('replace', '')}'")

    def delete_all_rules(self):
        if not self.rules:
            messagebox.showinfo("Information", "No rules to delete.")
            return
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete all rules?"):
            self.rules.clear()
            self.refresh_treeview()
            self.log_message("Deleted all rules.")

    def move_rule(self, direction):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Selection Error", "Please select a rule to move.")
            return
        
        index = self.tree.index(selected_item[0])
        new_index = index + direction

        if 0 <= new_index < len(self.rules):
            # Swap
            self.rules[index], self.rules[new_index] = self.rules[new_index], self.rules[index]
            self.refresh_treeview()
            # Select the item in its new position
            children = self.tree.get_children()
            self.tree.selection_set(children[new_index])
            self.log_message(f"Moved rule from row {index + 1} to {new_index + 1}.")
        else:
            self.log_message("Rule cannot be moved further in that direction.")

    def match_and_replace_tokens(self, field_val, find_val, replace_val, case_sensitive=False):
        """
        Splits field_val, find_val, and replace_val by underscores and performs subsequence matching.
        Deduplicates underscores tags case-insensitively, preserving order.
        """
        if not find_val:
            return field_val

        # Support exact end match using trailing dot
        if find_val.endswith("."):
            find_clean = find_val[:-1]
            field_clean = field_val.strip()
            if case_sensitive:
                if field_clean == find_clean:
                    return replace_val
            else:
                if field_clean.lower() == find_clean.lower():
                    return replace_val
            return field_val

        field_tokens = [t.strip() for t in field_val.split("_")]
        find_tokens = [t.strip() for t in find_val.split("_")]
        replace_tokens = [t.strip() for t in replace_val.split("_")]

        # Clean empty tokens
        find_tokens_clean = [t for t in find_tokens if t]
        replace_tokens_clean = [t for t in replace_tokens if t]

        if not find_tokens_clean:
            return field_val

        n = len(field_tokens)
        m = len(find_tokens_clean)

        if n < m:
            return field_val

        result = []
        i = 0
        matched = False
        while i < n:
            is_match = True
            if i + m <= n:
                for j in range(m):
                    tok_field = field_tokens[i+j].strip()
                    tok_find = find_tokens_clean[j].strip()
                    if case_sensitive:
                        if tok_field != tok_find:
                            is_match = False
                            break
                    else:
                        if tok_field.lower() != tok_find.lower():
                            is_match = False
                            break
            else:
                is_match = False

            if is_match:
                result.extend(replace_tokens_clean)
                i += m
                matched = True
            else:
                result.append(field_tokens[i])
                i += 1

        if matched:
            # Deduplicate tags preserving order and case of first encounter
            if len(result) > 1 and result[0].lower() in ["abiotic", "biotic"]:
                prefix = result[0]
                seen = set()
                deduped = [prefix]
                for r in result[1:]:
                    r_clean = r.strip()
                    r_lower = r_clean.lower()
                    if r_lower not in seen and r_clean != "":
                        seen.add(r_lower)
                        deduped.append(r_clean)
                return "_".join(deduped)
            else:
                # Deduplicate other list strings too if appropriate, or just keep as is
                # Target field (target / not-target) shouldn't be duplicated or have tags, so simple join is fine
                return "_".join([r.strip() for r in result if r.strip()])
        else:
            return field_val

    def process_annotation(self, annotation_str, search_hits_collector=None):
        if not annotation_str or not annotation_str.strip():
            return annotation_str

        # Split into elements
        parts = [p.strip() for p in annotation_str.split(",")]

        # Apply each active rule sequentially
        for rule_idx, rule in enumerate(self.rules):
            if not rule['active']:
                continue

            if rule.get('type') == 'human_conversion':
                # Custom logic for Biotic Human conversion
                if len(parts) >= 4:
                    biotic_field = parts[2]
                    
                    # Split by "_" to check tokens case-insensitively
                    biotic_tokens = [t.strip().lower() for t in biotic_field.split("_") if t.strip()]
                    has_human = any(t == "human" or t == "biotic human" or "human" in t for t in biotic_tokens)
                    
                    if has_human:
                        # 1. Change to biotic_mammal (meaning Biotic Mammal) if not already stated
                        has_mammal = any("mammal" in t for t in biotic_tokens)
                        
                        raw_biotic_tokens = [t.strip() for t in biotic_field.split("_") if t.strip()]
                        
                        # Find index of the human token in original case list
                        human_idx = -1
                        for idx_tok, tok in enumerate(raw_biotic_tokens):
                            tok_lower = tok.lower()
                            if tok_lower == "human" or tok_lower == "biotic human" or "human" in tok_lower:
                                human_idx = idx_tok
                                break
                        
                        if has_mammal:
                            # Mammal already exists, remove the human token
                            if human_idx != -1:
                                raw_biotic_tokens.pop(human_idx)
                        else:
                            # Replace human token with "Biotic Mammal"
                            if human_idx != -1:
                                raw_biotic_tokens[human_idx] = "Biotic Mammal"
                                
                        parts[2] = "_".join(raw_biotic_tokens)
                        
                        # 2. Put Homo sapiens_human_ at Species column (Field 3) if not stated
                        species_field = parts[3]
                        species_lower = species_field.lower()
                        if "homo sapiens" not in species_lower and "human" not in species_lower:
                            if species_field == "NA":
                                parts[3] = "Homo sapiens_human_"
                            else:
                                parts[3] = f"{species_field}_Homo sapiens_human_"
                continue

            if rule.get('type') == 'gibbon_conversion':
                # Custom logic for Biotic Gibbon conversion
                if len(parts) >= 4:
                    biotic_field = parts[2]
                    
                    # Split by "_" to check tokens case-insensitively
                    biotic_tokens = [t.strip().lower() for t in biotic_field.split("_") if t.strip()]
                    has_gibbon = any(t == "gibbon" or t == "biotic gibbon" or "gibbon" in t for t in biotic_tokens)
                    
                    if has_gibbon:
                        # 1. Change to biotic_mammal (meaning Biotic Mammal) if not already stated
                        has_mammal = any("mammal" in t for t in biotic_tokens)
                        
                        raw_biotic_tokens = [t.strip() for t in biotic_field.split("_") if t.strip()]
                        
                        # Find index of the gibbon token in original case list
                        gibbon_idx = -1
                        for idx_tok, tok in enumerate(raw_biotic_tokens):
                            tok_lower = tok.lower()
                            if tok_lower == "gibbon" or tok_lower == "biotic gibbon" or "gibbon" in tok_lower:
                                gibbon_idx = idx_tok
                                break
                        
                        if has_mammal:
                            # Mammal already exists, remove the gibbon token
                            if gibbon_idx != -1:
                                raw_biotic_tokens.pop(gibbon_idx)
                        else:
                            # Replace gibbon token with "Biotic Mammal"
                            if gibbon_idx != -1:
                                raw_biotic_tokens[gibbon_idx] = "Biotic Mammal"
                                
                        parts[2] = "_".join(raw_biotic_tokens)
                        
                        # 2. Put Hylobates albibarbis_Bornean white-bearded gibbon at Species column (Field 3) if not stated
                        species_field = parts[3]
                        species_lower = species_field.lower()
                        if "hylobates" not in species_lower and "gibbon" not in species_lower:
                            if species_field == "NA":
                                parts[3] = "Hylobates albibarbis_Bornean white-bearded gibbon"
                            else:
                                parts[3] = f"{species_field}_Hylobates albibarbis_Bornean white-bearded gibbon"
                continue

            if rule.get('type') == 'muntjac_conversion':
                # Custom logic for Biotic Muntjac conversion
                if len(parts) >= 4:
                    biotic_field = parts[2]
                    
                    # Split by "_" to check tokens case-insensitively
                    biotic_tokens = [t.strip().lower() for t in biotic_field.split("_") if t.strip()]
                    has_muntjac = any(t == "muntjac" or t == "biotic muntjac" or "muntjac" in t for t in biotic_tokens)
                    
                    if has_muntjac:
                        # 1. Change to biotic_mammal (meaning Biotic Mammal) if not already stated
                        has_mammal = any("mammal" in t for t in biotic_tokens)
                        
                        raw_biotic_tokens = [t.strip() for t in biotic_field.split("_") if t.strip()]
                        
                        # Find index of the muntjac token in original case list
                        muntjac_idx = -1
                        for idx_tok, tok in enumerate(raw_biotic_tokens):
                            tok_lower = tok.lower()
                            if tok_lower == "muntjac" or tok_lower == "biotic muntjac" or "muntjac" in tok_lower:
                                muntjac_idx = idx_tok
                                break
                        
                        if has_mammal:
                            # Mammal already exists, remove the muntjac token
                            if muntjac_idx != -1:
                                raw_biotic_tokens.pop(muntjac_idx)
                        else:
                            # Replace muntjac token with "Biotic Mammal"
                            if muntjac_idx != -1:
                                raw_biotic_tokens[muntjac_idx] = "Biotic Mammal"
                                
                        parts[2] = "_".join(raw_biotic_tokens)
                        
                        # 2. Put Muntiacus atherodes_Bornean yellow muntjac at Species column (Field 3) if not stated
                        species_field = parts[3]
                        species_lower = species_field.lower()
                        if "muntiacus" not in species_lower and "muntjac" not in species_lower:
                            if species_field == "NA":
                                parts[3] = "Muntiacus atherodes_Bornean yellow muntjac"
                            else:
                                parts[3] = f"{species_field}_Muntiacus atherodes_Bornean yellow muntjac"
                continue

            if rule.get('type') == 'insect_conversion':
                # Custom logic for Biotic Insect conversion
                if len(parts) >= 4:
                    biotic_field = parts[2]
                    
                    # Split by "_" to check tokens case-insensitively
                    biotic_tokens = [t.strip().lower() for t in biotic_field.split("_") if t.strip()]
                    has_insect = any(t == "biotic insect" or t == "insect" for t in biotic_tokens)
                    
                    if has_insect:
                        # Put Unknown insect at Species column (Field 3) if not stated
                        species_field = parts[3]
                        species_lower = species_field.lower()
                        if "unknown insect" not in species_lower:
                            if species_field == "NA":
                                parts[3] = "Unknown insect"
                            else:
                                parts[3] = f"{species_field}_Unknown insect"
                continue

            cond = rule['condition'].strip()
            invert = rule.get('invert', False)
            case_sensitive = rule.get('case_sensitive', False)
            
            if cond:
                is_exact_cond = cond.endswith(".")
                cond_clean = cond[:-1] if is_exact_cond else cond

                if cond.lower() == "monkey":
                    # No monkey means no Hylobates, Pongo, or Presbytis (case-insensitive)
                    primates = ["hylobates", "pongo", "presbytis"]
                    cond_present = any(p in annotation_str.lower() for p in primates)
                else:
                    field_scope = rule.get('field_scope', 'All Fields')
                    field_idx = self.get_field_index(field_scope)

                    if is_exact_cond:
                        # Exact matching on target field(s)
                        if field_idx != -1:
                            if field_idx < len(parts):
                                val_to_check = parts[field_idx].strip()
                                if case_sensitive:
                                    cond_present = (val_to_check == cond_clean)
                                else:
                                    cond_present = (val_to_check.lower() == cond_clean.lower())
                            else:
                                cond_present = False
                        else:
                            # Check if any field matches exactly
                            cond_present = False
                            for part in parts:
                                val_to_check = part.strip()
                                if case_sensitive:
                                    if val_to_check == cond_clean:
                                        cond_present = True
                                        break
                                else:
                                    if val_to_check.lower() == cond_clean.lower():
                                        cond_present = True
                                        break
                    else:
                        # Substring matching (standard)
                        if field_idx != -1:
                            if field_idx < len(parts):
                                val_to_check = parts[field_idx]
                                if case_sensitive:
                                    cond_present = cond_clean in val_to_check
                                else:
                                    cond_present = cond_clean.lower() in val_to_check.lower()
                            else:
                                cond_present = False
                        else:
                            if case_sensitive:
                                cond_present = cond_clean in annotation_str
                            else:
                                cond_present = cond_clean.lower() in annotation_str.lower()
                
                if (not invert and not cond_present) or (invert and cond_present):
                    continue

            find_val = rule['find'].strip()
            replace_val = rule['replace'].strip()
            field_scope = rule.get('field_scope', 'All Fields')
            field_idx = self.get_field_index(field_scope)

            if not replace_val:
                # Search Only Rule
                is_exact_find = find_val.endswith(".")
                find_clean = find_val[:-1] if is_exact_find else find_val
                
                if field_idx != -1:
                    if field_idx < len(parts):
                        term_to_check = parts[field_idx].strip()
                        if is_exact_find:
                            if case_sensitive:
                                match = (term_to_check == find_clean)
                            else:
                                match = (term_to_check.lower() == find_clean.lower())
                        else:
                            if case_sensitive:
                                match = find_clean in term_to_check
                            else:
                                match = find_clean.lower() in term_to_check.lower()
                        
                        if match:
                            if search_hits_collector is not None:
                                search_hits_collector.add(rule_idx)
                else:
                    if is_exact_find:
                        # Check if any field is exactly the find_clean
                        match = False
                        for part in parts:
                            term_to_check = part.strip()
                            if case_sensitive:
                                if term_to_check == find_clean:
                                    match = True
                                    break
                            else:
                                if term_to_check.lower() == find_clean.lower():
                                    match = True
                                    break
                    else:
                        if case_sensitive:
                            match = find_clean in annotation_str
                        else:
                            match = find_clean.lower() in annotation_str.lower()
                    
                    if match:
                        if search_hits_collector is not None:
                            search_hits_collector.add(rule_idx)
                continue

            new_parts = []
            for i, part in enumerate(parts):
                if field_idx == -1 or field_idx == i:
                    new_parts.append(self.match_and_replace_tokens(part, find_val, replace_val, case_sensitive))
                else:
                    new_parts.append(part)
            parts = new_parts

        return ", ".join(parts)

    def run_replacements(self):
        target = self.target_dir.get().strip()
        if not os.path.exists(target):
            messagebox.showerror("Error", f"The directory '{target}' does not exist.")
            return

        # Check if there are active rules
        active_rules = [r for r in self.rules if r['active']]
        if not active_rules:
            messagebox.showwarning("Warning", "There are no active rules to apply.")
            return

        # Scan for txt files
        txt_files = []
        if os.path.isfile(target):
            if target.endswith(".txt"):
                txt_files.append(target)
        else:
            if self.recurse_subfolders.get():
                for root, _, files in os.walk(target):
                    # Skip hidden dirs or virtualenvs if any
                    if "__pycache__" in root or "/." in root:
                        continue
                    for file in files:
                        if file.endswith(".txt"):
                            txt_files.append(os.path.join(root, file))
            else:
                for file in os.listdir(target):
                    if file.endswith(".txt"):
                        txt_files.append(os.path.join(target, file))

        if not txt_files:
            messagebox.showinfo("No Files", "No .txt files found to process.")
            self.log_message("Scan finished: 0 .txt files found.")
            return

        self.log_message(f"Starting processing on {len(txt_files)} files...")
        self.btn_run.configure(state=tk.DISABLED, bg=self.fg_muted)
        self.root.update_idletasks()

        processed_files = 0
        modified_files = 0
        total_rows_modified = 0
        
        # Track file matches for Search-only rules
        all_search_results = {idx: [] for idx in range(len(self.rules))}

        # Loop through files
        for file_path in sorted(txt_files):
            # Check if file has header formatting
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    first_line = f.readline()
                if not first_line or "Selection" not in first_line or "Annotation" not in first_line:
                    continue
            except Exception:
                # Try UTF-16 in case of Raven export
                try:
                    with open(file_path, "r", encoding="utf-16") as f:
                        first_line = f.readline()
                    if not first_line or "Selection" not in first_line or "Annotation" not in first_line:
                        continue
                except Exception:
                    continue

            processed_files += 1
            
            # Read full content
            encoding_to_use = "utf-8"
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception:
                try:
                    with open(file_path, "r", encoding="utf-16") as f:
                        content = f.read()
                        encoding_to_use = "utf-16"
                except Exception as e:
                    self.log_message(f"⚠️ Error reading '{os.path.basename(file_path)}': {e}")
                    continue

            lines = content.splitlines(keepends=True)
            if not lines:
                continue

            header_line = lines[0]
            headers = [h.strip() for h in header_line.split("\t")]
            if "Annotation" not in headers:
                continue

            annotation_idx = headers.index("Annotation")
            file_modified = False
            file_rows_modified = 0
            new_lines = [header_line]
            
            # File search hits for this file
            search_hits = set()

            for idx, line in enumerate(lines[1:], start=2):
                if not line.strip():
                    new_lines.append(line)
                    continue

                columns = line.split("\t")
                if len(columns) <= annotation_idx:
                    new_lines.append(line)
                    continue

                # Strip trailing line endings for the last element
                orig_annot = columns[annotation_idx].strip()
                new_annot = self.process_annotation(orig_annot, search_hits)

                if orig_annot != new_annot:
                    # Preserve line ending
                    line_ending = ""
                    raw_cols = list(columns)
                    last_val = raw_cols[-1]
                    for ending in ["\r\n", "\n"]:
                        if last_val.endswith(ending):
                            line_ending = ending
                            raw_cols[-1] = last_val[:-len(ending)]
                            break

                    raw_cols[annotation_idx] = new_annot
                    new_line = "\t".join(raw_cols) + line_ending
                    new_lines.append(new_line)
                    
                    file_rows_modified += 1
                    file_modified = True
                else:
                    new_lines.append(line)

            if file_modified:
                try:
                    new_content = "".join(new_lines)
                    with open(file_path, "w", encoding=encoding_to_use) as f:
                        f.write(new_content)
                    
                    self.log_message(f"✅ Modified '{os.path.basename(file_path)}' ({file_rows_modified} rows updated)")
                    modified_files += 1
                    total_rows_modified += file_rows_modified
                except Exception as e:
                    self.log_message(f"❌ Error writing '{os.path.basename(file_path)}': {e}")
            
            # Record search hits for this file
            for rule_idx in search_hits:
                all_search_results[rule_idx].append(file_path)

        # Summary
        self.btn_run.configure(state=tk.NORMAL, bg=self.accent_green)
        
        # Log search results
        has_search_results = False
        for idx, rule in enumerate(self.rules):
            if rule['active'] and not rule['replace'].strip():
                has_search_results = True
                self.log_message(f"\n🔍 Search results for: Find '{rule['find']}'" + (f" (Condition: NOT {rule['condition']})" if (rule['condition'] and rule.get('invert')) else (f" (Condition: {rule['condition']})" if rule['condition'] else "")))
                hits = all_search_results.get(idx, [])
                if hits:
                    for h in sorted(hits):
                        self.log_message(f"  - {os.path.abspath(h)}")
                else:
                    self.log_message("  (No files matched)")
        
        if has_search_results:
            self.log_message("=" * 60)
        self.log_message("=" * 60)
        self.log_message("PROCESSING COMPLETE")
        self.log_message(f"  Scanned selection files: {processed_files}")
        self.log_message(f"  Modified files:          {modified_files}")
        self.log_message(f"  Total rows modified:    {total_rows_modified}")
        self.log_message("=" * 60)

        messagebox.showinfo(
            "Success", 
            f"Processing complete!\n\nFiles Scanned: {processed_files}\nFiles Modified: {modified_files}\nRows Updated: {total_rows_modified}"
        )

    def run_trim_underscores(self):
        target = self.target_dir.get().strip()
        if not os.path.exists(target):
            messagebox.showerror("Error", f"The directory '{target}' does not exist.")
            return

        field_scope = self.combo_field.get()
        field_idx = self.get_field_index(field_scope)

        # Scan for txt files
        txt_files = []
        if os.path.isfile(target):
            if target.endswith(".txt"):
                txt_files.append(target)
        else:
            if self.recurse_subfolders.get():
                for root, _, files in os.walk(target):
                    if "__pycache__" in root or "/." in root:
                        continue
                    for file in files:
                        if file.endswith(".txt"):
                            txt_files.append(os.path.join(root, file))
            else:
                for file in os.listdir(target):
                    if file.endswith(".txt"):
                        txt_files.append(os.path.join(target, file))

        if not txt_files:
            messagebox.showinfo("No Files", "No .txt files found to process.")
            return

        self.log_message(f"Starting underscore trimming on column '{field_scope}' for {len(txt_files)} files...")
        self.btn_trim.configure(state=tk.DISABLED, bg=self.fg_muted)
        self.root.update_idletasks()

        processed_files = 0
        modified_files = 0
        total_rows_modified = 0

        for file_path in sorted(txt_files):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    first_line = f.readline()
                if not first_line or "Selection" not in first_line or "Annotation" not in first_line:
                    continue
            except Exception:
                try:
                    with open(file_path, "r", encoding="utf-16") as f:
                        first_line = f.readline()
                    if not first_line or "Selection" not in first_line or "Annotation" not in first_line:
                        continue
                except Exception:
                    continue

            processed_files += 1
            encoding_to_use = "utf-8"
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception:
                try:
                    with open(file_path, "r", encoding="utf-16") as f:
                        content = f.read()
                        encoding_to_use = "utf-16"
                except Exception as e:
                    self.log_message(f"⚠️ Error reading '{os.path.basename(file_path)}': {e}")
                    continue

            lines = content.splitlines(keepends=True)
            if not lines:
                continue

            header_line = lines[0]
            headers = [h.strip() for h in header_line.split("\t")]
            if "Annotation" not in headers:
                continue

            annotation_idx = headers.index("Annotation")
            file_modified = False
            file_rows_modified = 0
            new_lines = [header_line]

            for idx, line in enumerate(lines[1:], start=2):
                if not line.strip():
                    new_lines.append(line)
                    continue

                columns = line.split("\t")
                if len(columns) <= annotation_idx:
                    new_lines.append(line)
                    continue

                orig_annot = columns[annotation_idx].strip()
                
                # Trim underscores inside orig_annot for the chosen column
                parts = [p.strip() for p in orig_annot.split(",")]
                annot_changed = False
                new_parts = []
                for i, part in enumerate(parts):
                    if field_idx == -1 or field_idx == i:
                        p_clean = part.strip()
                        while p_clean.startswith("_") or p_clean.endswith("_"):
                            p_clean = p_clean.strip("_").strip()
                        if p_clean != part:
                            annot_changed = True
                        new_parts.append(p_clean)
                    else:
                        new_parts.append(part)

                new_annot = ", ".join(new_parts)

                if annot_changed:
                    # Preserve line ending
                    line_ending = ""
                    raw_cols = list(columns)
                    last_val = raw_cols[-1]
                    for ending in ["\r\n", "\n"]:
                        if last_val.endswith(ending):
                            line_ending = ending
                            raw_cols[-1] = last_val[:-len(ending)]
                            break

                    raw_cols[annotation_idx] = new_annot
                    new_line = "\t".join(raw_cols) + line_ending
                    new_lines.append(new_line)
                    file_rows_modified += 1
                    file_modified = True
                else:
                    new_lines.append(line)

            if file_modified:
                try:
                    new_content = "".join(new_lines)
                    with open(file_path, "w", encoding=encoding_to_use) as f:
                        f.write(new_content)
                    self.log_message(f"✓ Trimmed {file_rows_modified} annotations in '{os.path.basename(file_path)}'")
                    modified_files += 1
                    total_rows_modified += file_rows_modified
                except Exception as e:
                    self.log_message(f"⚠️ Error writing '{os.path.basename(file_path)}': {e}")

        self.btn_trim.configure(state=tk.NORMAL, bg="#e67e22")
        self.log_message(f"\n✨ Trimming Complete!")
        self.log_message(f"- Scanned Files: {processed_files}")
        self.log_message(f"- Modified Files: {modified_files}")
        self.log_message(f"- Total Rows Modified: {total_rows_modified}\n")
        messagebox.showinfo("Success", f"Underscore trimming complete!\nModified {modified_files} files.")

    def check_row_consistency(self):
        target = self.target_dir.get().strip()
        if not os.path.exists(target):
            messagebox.showerror("Error", f"The directory '{target}' does not exist.")
            return

        # Scan for txt files
        txt_files = []
        if os.path.isfile(target):
            if target.endswith(".txt"):
                txt_files.append(target)
        else:
            if self.recurse_subfolders.get():
                for root, _, files in os.walk(target):
                    if "__pycache__" in root or "/." in root:
                        continue
                    for file in files:
                        if file.endswith(".txt"):
                            txt_files.append(os.path.join(root, file))
            else:
                for file in os.listdir(target):
                    if file.endswith(".txt"):
                        txt_files.append(os.path.join(target, file))

        if not txt_files:
            messagebox.showinfo("No Files", "No .txt files found to check.")
            return

        self.log_message(f"Starting row consistency check on {len(txt_files)} files...")
        self.btn_consistency.configure(state=tk.DISABLED, bg=self.fg_muted)
        self.root.update_idletasks()

        inconsistent_files = []
        errors = 0

        for file_path in sorted(txt_files):
            try:
                # Read content
                encoding_to_use = "utf-8"
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception:
                    with open(file_path, "r", encoding="utf-16") as f:
                        content = f.read()
                        encoding_to_use = "utf-16"

                lines = content.splitlines()
                if not lines:
                    continue

                header_line = lines[0]
                headers = [h.strip() for h in header_line.split("\t")]
                if "Annotation" not in headers:
                    continue

                annotation_idx = headers.index("Annotation")
                
                # Gather annotation values for all valid data rows
                row_annotations = []
                for line in lines[1:]:
                    if not line.strip():
                        continue
                    columns = line.split("\t")
                    if len(columns) <= annotation_idx:
                        continue
                    row_annotations.append(columns[annotation_idx].strip())

                if len(row_annotations) < 2:
                    # Skip check if fewer than 2 rows
                    continue

                # Compare prefix parts up to Species (first 4 fields: Target, Abiotic, Biotic, Species)
                first_row_parts = [p.strip() for p in row_annotations[0].split(",")]
                first_four_fields = first_row_parts[:4]
                
                is_consistent = True
                for other_annot in row_annotations[1:]:
                    other_parts = [p.strip() for p in other_annot.split(",")]
                    other_four_fields = other_parts[:4]
                    
                    if len(first_four_fields) != len(other_four_fields):
                        is_consistent = False
                        break
                    
                    # Exact case-sensitive comparison of fields
                    for f1, f2 in zip(first_four_fields, other_four_fields):
                        if f1 != f2:
                            is_consistent = False
                            break
                    if not is_consistent:
                        break

                if not is_consistent:
                    inconsistent_files.append(file_path)

            except Exception as e:
                self.log_message(f"⚠️ Error checking '{os.path.basename(file_path)}': {e}")
                errors += 1

        self.btn_consistency.configure(state=tk.NORMAL, bg="#9b59b6")
        self.root.update_idletasks()

        if inconsistent_files:
            self.log_message(f"\n❌ FOUND {len(inconsistent_files)} INCONSISTENT FILES:")
            for f in inconsistent_files:
                self.log_message(f"  - {f}")
            messagebox.showwarning("Consistency Check Completed", f"Found {len(inconsistent_files)} files with inconsistent rows (until Species column). Check the log for file paths.")
        else:
            self.log_message("\n✅ Consistency check completed: All files are consistent until Species column!")
            messagebox.showinfo("Consistency Check Completed", "All files are 100% consistent until Species column!")

    def sync_and_check_species(self):
        target = self.target_dir.get().strip()
        if not os.path.exists(target):
            messagebox.showerror("Error", f"The directory '{target}' does not exist.")
            return

        # Scan for txt files
        txt_files = []
        if os.path.isfile(target):
            if target.endswith(".txt"):
                txt_files.append(target)
        else:
            if self.recurse_subfolders.get():
                for root, _, files in os.walk(target):
                    if "__pycache__" in root or "/." in root:
                        continue
                    for file in files:
                        if file.endswith(".txt"):
                            txt_files.append(os.path.join(root, file))
            else:
                for file in os.listdir(target):
                    if file.endswith(".txt"):
                        txt_files.append(os.path.join(target, file))

        if not txt_files:
            messagebox.showinfo("No Files", "No .txt files found to process.")
            return

        self.log_message(f"Starting species sync & monkey check on {len(txt_files)} files...")
        self.btn_sync_species.configure(state=tk.DISABLED, bg=self.fg_muted)
        self.root.update_idletasks()

        modified_files = 0
        monkey_mismatch_files = []
        errors = 0

        for file_path in sorted(txt_files):
            try:
                # Read content
                encoding_to_use = "utf-8"
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception:
                    with open(file_path, "r", encoding="utf-16") as f:
                        content = f.read()
                        encoding_to_use = "utf-16"

                lines = content.splitlines(keepends=True)
                if not lines:
                    continue

                header_line = lines[0]
                headers = [h.strip() for h in header_line.split("\t")]
                if "Annotation" not in headers:
                    continue

                annotation_idx = headers.index("Annotation")

                # Find first two valid data lines
                data_line_indices = []
                for idx, line in enumerate(lines[1:], start=1):
                    if line.strip():
                        columns = line.split("\t")
                        if len(columns) > annotation_idx:
                            data_line_indices.append(idx)
                    if len(data_line_indices) == 2:
                        break

                if len(data_line_indices) < 2:
                    continue

                idx1, idx2 = data_line_indices[0], data_line_indices[1]
                cols1 = lines[idx1].split("\t")
                cols2 = lines[idx2].split("\t")

                # Strip trailing line endings for annotation
                annot1_raw = cols1[annotation_idx]
                annot2_raw = cols2[annotation_idx]

                # Strip line ending for processing
                annot1 = annot1_raw.rstrip("\r\n")
                annot2 = annot2_raw.rstrip("\r\n")

                parts1 = [p.strip() for p in annot1.split(",")]
                parts2 = [p.strip() for p in annot2.split(",")]

                if len(parts1) < 4 or len(parts2) < 4:
                    continue

                species1 = parts1[3]
                species2 = parts2[3]

                # 1. Check monkey mismatch/presence
                primates = ["hylobates", "pongo", "presbytis"]
                row1_has_monkey = any(p in species1.lower() for p in primates)
                row2_has_monkey = any(p in species2.lower() for p in primates)

                if row1_has_monkey != row2_has_monkey:
                    # Print location if one has monkey but the other doesn't (monkey mismatch)
                    print(f"Monkey mismatch in: {os.path.abspath(file_path)}")
                    self.log_message(f"🐒 Monkey mismatch: {os.path.abspath(file_path)}")
                    monkey_mismatch_files.append(file_path)
                else:
                    # Either both have monkey, or both don't have monkey
                    if species1 != species2:
                        # Determine line ending of line 1
                        line_ending = ""
                        for ending in ["\r\n", "\n"]:
                            if lines[idx1].endswith(ending):
                                line_ending = ending
                                break
                        if not line_ending:
                            line_ending = "\n"

                        # Clean columns of lines[idx1] from line endings
                        raw_cols = [col.rstrip("\r\n") for col in cols1]
                        
                        # copy row2's species to row1's species
                        parts1[3] = species2
                        new_annot1 = ", ".join(parts1)
                        raw_cols[annotation_idx] = new_annot1
                        
                        new_line1 = "\t".join(raw_cols) + line_ending
                        lines[idx1] = new_line1
                        
                        # Write updated content back to the file
                        new_content = "".join(lines)
                        with open(file_path, "w", encoding=encoding_to_use) as f:
                            f.write(new_content)
                        
                        self.log_message(f"✅ Synced species in '{os.path.basename(file_path)}': '{species1}' -> '{species2}'")
                        modified_files += 1

            except Exception as e:
                self.log_message(f"⚠️ Error processing '{os.path.basename(file_path)}': {e}")
                errors += 1

        self.btn_sync_species.configure(state=tk.NORMAL, bg="#3498db")
        self.root.update_idletasks()

        if monkey_mismatch_files:
            self.log_message(f"\n⚠️ FOUND {len(monkey_mismatch_files)} FILES WITH MONKEY MISMATCHES:")
            for f in monkey_mismatch_files:
                self.log_message(f"  - {f}")
            messagebox.showwarning(
                "Species Sync Completed",
                f"Species sync completed!\n\nFiles modified: {modified_files}\n⚠️ Found {len(monkey_mismatch_files)} files with monkey mismatches. Check the log for file paths."
            )
        else:
            self.log_message(f"\n✅ Species sync completed. Files modified: {modified_files}. No monkey mismatches found!")
            messagebox.showinfo(
                "Species Sync Completed",
                f"Species sync completed!\n\nFiles modified: {modified_files}\nNo monkey mismatches found."
            )

    def check_monkey_biotic_consistency(self):
        target = self.target_dir.get().strip()
        if not os.path.exists(target):
            messagebox.showerror("Error", f"The directory '{target}' does not exist.")
            return

        # Scan for txt files
        txt_files = []
        if os.path.isfile(target):
            if target.endswith(".txt"):
                txt_files.append(target)
        else:
            if self.recurse_subfolders.get():
                for root, _, files in os.walk(target):
                    if "__pycache__" in root or "/." in root:
                        continue
                    for file in files:
                        if file.endswith(".txt"):
                            txt_files.append(os.path.join(root, file))
            else:
                for file in os.listdir(target):
                    if file.endswith(".txt"):
                        txt_files.append(os.path.join(target, file))

        if not txt_files:
            messagebox.showinfo("No Files", "No .txt files found to check.")
            return

        self.log_message(f"Starting monkey vs biotic_mammal fix on {len(txt_files)} files...")
        self.btn_monkey_biotic.configure(state=tk.DISABLED, bg=self.fg_muted)
        self.root.update_idletasks()

        inconsistent_files = []
        errors = 0

        for file_path in sorted(txt_files):
            try:
                # Read content
                encoding_to_use = "utf-8"
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception:
                    with open(file_path, "r", encoding="utf-16") as f:
                        content = f.read()
                        encoding_to_use = "utf-16"

                lines = content.splitlines(keepends=True)
                if not lines:
                    continue

                header_line = lines[0]
                headers = [h.strip() for h in header_line.split("\t")]
                if "Annotation" not in headers:
                    continue

                annotation_idx = headers.index("Annotation")
                
                # Check if any row in the file contains a monkey in the species field
                primates = ["hylobates", "pongo", "presbytis"]
                any_monkey_in_file = False
                for line in lines[1:]:
                    if not line.strip():
                        continue
                    columns = line.split("\t")
                    if len(columns) > annotation_idx:
                        annot = columns[annotation_idx].rstrip("\r\n")
                        parts = [p.strip() for p in annot.split(",")]
                        if len(parts) >= 4:
                            species_field = parts[3]
                            if any(p in species_field.lower() for p in primates):
                                any_monkey_in_file = True
                                break

                new_lines = [header_line]
                file_rows_modified = 0
                file_modified = False

                for line in lines[1:]:
                    if not line.strip():
                        new_lines.append(line)
                        continue
                    columns = line.split("\t")
                    if len(columns) <= annotation_idx:
                        new_lines.append(line)
                        continue

                    annot_raw = columns[annotation_idx]
                    annot = annot_raw.rstrip("\r\n")
                    parts = [p.strip() for p in annot.split(",")]

                    if len(parts) < 4:
                        new_lines.append(line)
                        continue

                    biotic_field = parts[2]
                    
                    # We check if we need to add "Biotic Mammal" because a monkey is present anywhere in this file
                    biotic_clean = biotic_field.lower().replace("_", " ")
                    has_biotic_mammal = "biotic mammal" in biotic_clean

                    if any_monkey_in_file and not has_biotic_mammal:
                        # Append "Biotic Mammal"
                        if not biotic_field.strip():
                            new_biotic = "Biotic_Biotic Mammal"
                        elif biotic_field.strip() == "Biotic":
                            new_biotic = "Biotic_Biotic Mammal"
                        else:
                            new_biotic = biotic_field.strip() + "_Biotic Mammal"
                        
                        parts[2] = new_biotic
                        new_annot = ", ".join(parts)

                        # Determine line ending
                        line_ending = ""
                        for ending in ["\r\n", "\n"]:
                            if line.endswith(ending):
                                line_ending = ending
                                break
                        if not line_ending:
                            line_ending = "\n"

                        # Clean columns of line endings
                        raw_cols = [col.rstrip("\r\n") for col in columns]
                        raw_cols[annotation_idx] = new_annot
                        new_line = "\t".join(raw_cols) + line_ending
                        new_lines.append(new_line)
                        
                        file_rows_modified += 1
                        file_modified = True
                    else:
                        new_lines.append(line)

                if file_modified:
                    # Write updated content back to the file
                    new_content = "".join(new_lines)
                    with open(file_path, "w", encoding=encoding_to_use) as f:
                        f.write(new_content)
                    inconsistent_files.append(file_path)
                    self.log_message(f"✅ Fixed monkey vs biotic_mammal in '{os.path.basename(file_path)}' ({file_rows_modified} rows updated)")

            except Exception as e:
                self.log_message(f"⚠️ Error processing '{os.path.basename(file_path)}': {e}")
                errors += 1

        self.btn_monkey_biotic.configure(state=tk.NORMAL, bg="#1abc9c")
        self.root.update_idletasks()

        if inconsistent_files:
            self.log_message(f"\n⚡ FIXED {len(inconsistent_files)} FILES (added 'Biotic Mammal' to Field 3 when monkey is in species):")
            for f in inconsistent_files:
                self.log_message(f"  - {os.path.abspath(f)}")
            messagebox.showinfo(
                "Monkey vs Biotic Sync Completed",
                f"Fixed {len(inconsistent_files)} files where 'Biotic Mammal' was missing in Field 3 for monkey annotations. Check the log for file paths."
            )
        else:
            self.log_message("\n✅ Monkey vs Biotic check completed: All files are already consistent!")
            messagebox.showinfo(
                "Monkey vs Biotic Sync Completed",
                "All files are consistent (no files found missing 'Biotic Mammal' in Field 3 for monkey annotations)."
            )

    def check_directory_targets(self):
        target = self.target_dir.get().strip()
        if not os.path.exists(target):
            messagebox.showerror("Error", f"The directory '{target}' does not exist.")
            return

        # Scan for txt files
        txt_files = []
        if os.path.isfile(target):
            if target.endswith(".txt"):
                txt_files.append(target)
        else:
            if self.recurse_subfolders.get():
                for root, _, files in os.walk(target):
                    if "__pycache__" in root or "/." in root:
                        continue
                    for file in files:
                        if file.endswith(".txt"):
                            txt_files.append(os.path.join(root, file))
            else:
                for file in os.listdir(target):
                    if file.endswith(".txt"):
                        txt_files.append(os.path.join(target, file))

        if not txt_files:
            messagebox.showinfo("No Files", "No .txt files found to check.")
            return

        self.log_message(f"Starting folder target mismatch & power density check on {len(txt_files)} files...")
        self.btn_check_dir_targets.configure(state=tk.DISABLED, bg=self.fg_muted)
        self.root.update_idletasks()

        folder_mismatch_details = []  # dicts with file, species_found, expected_folders, actual_folder
        pd_issue_details = []          # dicts with file, reason
        errors = 0

        for file_path in sorted(txt_files):
            try:
                abs_path = os.path.abspath(file_path)
                dir_parts_upper = [p.upper() for p in os.path.dirname(abs_path).split(os.sep)]

                is_in_orr = "ORR" in dir_parts_upper
                is_in_gib = "GIB" in dir_parts_upper
                is_in_rlm = "RLM" in dir_parts_upper
                is_in_neg = any("NEG" in p for p in dir_parts_upper)

                # Read content
                encoding_to_use = "utf-8"
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception:
                    with open(file_path, "r", encoding="utf-16") as f:
                        content = f.read()
                        encoding_to_use = "utf-16"

                lines = content.splitlines()
                if not lines:
                    continue

                header_line = lines[0]
                headers = [h.strip() for h in header_line.split("\t")]
                if "Annotation" not in headers:
                    continue

                annotation_idx = headers.index("Annotation")

                # Locate Avg Power Density column if present
                pd_idx = None
                for i, h in enumerate(headers):
                    if "power density" in h.lower():
                        pd_idx = i
                        break

                has_gib = False
                has_orr = False
                has_rlm = False

                pd_empty_rows = []

                for row_idx, line in enumerate(lines[1:], start=2):
                    if not line.strip():
                        continue
                    columns = [c.strip() for c in line.split("\t")]
                    if len(columns) <= annotation_idx:
                        continue

                    annot = columns[annotation_idx]
                    parts = [p.strip() for p in annot.split(",")]
                    species_text = (parts[3] if len(parts) >= 4 else annot).lower()

                    if "hylobates" in species_text or "gibbon" in species_text:
                        has_gib = True
                    if "pongo" in species_text or "orangutan" in species_text:
                        has_orr = True
                    if "presbytis" in species_text or "red leaf" in species_text or "langur" in species_text or "rubicunda" in species_text:
                        has_rlm = True

                # Check 1: Folder Species Target Matching
                valid_folders = set()
                if has_gib: valid_folders.add("GIB")
                if has_orr: valid_folders.add("ORR")
                if has_rlm: valid_folders.add("RLM")
                if not valid_folders: valid_folders.add("Negative")

                matched_folder = False
                if "GIB" in valid_folders and is_in_gib: matched_folder = True
                if "ORR" in valid_folders and is_in_orr: matched_folder = True
                if "RLM" in valid_folders and is_in_rlm: matched_folder = True
                if "Negative" in valid_folders and is_in_neg: matched_folder = True

                if not matched_folder:
                    species_found = []
                    if has_gib: species_found.append("Gibbon")
                    if has_orr: species_found.append("ORR")
                    if has_rlm: species_found.append("Red Leaf")
                    if not species_found: species_found.append("None (Negative)")

                    folder_mismatch_details.append({
                        'file': file_path,
                        'species_found': ", ".join(species_found),
                        'expected_folders': " or ".join(sorted(list(valid_folders))),
                        'actual_folder': os.path.basename(os.path.dirname(abs_path))
                    })

                # Check 2: Avg Power Density Column & Row 2 Number Check
                if pd_idx is None:
                    pd_issue_details.append({
                        'file': file_path,
                        'reason': "Missing 'Avg Power Density' column header"
                    })
                else:
                    data_lines = [l for l in lines[1:] if l.strip()]
                    if len(data_lines) < 2:
                        pd_issue_details.append({
                            'file': file_path,
                            'reason': "Less than 2 data lines (missing Spectrogram Row 2)"
                        })
                    else:
                        row2_cols = [c.strip() for c in data_lines[1].split("\t")]
                        row2_pd_val = row2_cols[pd_idx] if len(row2_cols) > pd_idx else ""

                        has_number = False
                        if row2_pd_val:
                            try:
                                float(row2_pd_val)
                                has_number = True
                            except ValueError:
                                has_number = any(c.isdigit() for c in row2_pd_val)

                        if not has_number:
                            pd_issue_details.append({
                                'file': file_path,
                                'reason': f"Row 2 (Spectrogram) missing valid power density number (value: '{row2_pd_val}')"
                            })

            except Exception as e:
                self.log_message(f"⚠️ Error checking '{os.path.basename(file_path)}': {e}")
                errors += 1

        self.btn_check_dir_targets.configure(state=tk.NORMAL, bg="#f1c40f")
        self.root.update_idletasks()

        # Log results
        if folder_mismatch_details:
            self.log_message(f"\n❌ FOUND {len(folder_mismatch_details)} FOLDER SPECIES MISMATCHES:")
            for detail in folder_mismatch_details:
                self.log_message(f"  📂 File: {os.path.abspath(detail['file'])}")
                self.log_message(f"    - Species annotated: {detail['species_found']} | Expected folder: {detail['expected_folders']} | Actual folder: '{detail['actual_folder']}'")
        else:
            self.log_message("\n✅ Folder species check completed: All files are in their correct species/negative folder!")

        if pd_issue_details:
            self.log_message(f"\n⚠️ FOUND {len(pd_issue_details)} FILES WITH AVG POWER DENSITY ISSUES:")
            for detail in pd_issue_details:
                self.log_message(f"  📂 File: {os.path.abspath(detail['file'])}")
                self.log_message(f"    - Issue: {detail['reason']}")
        else:
            self.log_message("\n✅ Avg Power Density check completed: All files have valid Avg Power Density column and values!")

        # Dialog Box
        total_issues = len(folder_mismatch_details) + len(pd_issue_details)
        if total_issues > 0:
            messagebox.showwarning(
                "Check Completed with Issues",
                f"Check completed!\n\n• Folder Species Mismatches: {len(folder_mismatch_details)} file(s)\n• Avg Power Density Issues: {len(pd_issue_details)} file(s)\n\nCheck the log for file details."
            )
        else:
            messagebox.showinfo(
                "Check Completed",
                "All files obey folder species placement and have valid Avg Power Density filled!"
            )

    def check_monkey_target_consistency(self):
        target = self.target_dir.get().strip()
        if not os.path.exists(target):
            messagebox.showerror("Error", f"The directory '{target}' does not exist.")
            return

        # Scan for txt files
        txt_files = []
        if os.path.isfile(target):
            if target.endswith(".txt"):
                txt_files.append(target)
        else:
            if self.recurse_subfolders.get():
                for root, _, files in os.walk(target):
                    if "__pycache__" in root or "/." in root:
                        continue
                    for file in files:
                        if file.endswith(".txt"):
                            txt_files.append(os.path.join(root, file))
            else:
                for file in os.listdir(target):
                    if file.endswith(".txt"):
                        txt_files.append(os.path.join(target, file))

        if not txt_files:
            messagebox.showinfo("No Files", "No .txt files found to check.")
            return

        self.log_message(f"Starting monkey vs target/not-target check on {len(txt_files)} files...")
        self.btn_check_monkey_target.configure(state=tk.DISABLED, bg=self.fg_muted)
        self.root.update_idletasks()

        mismatch_details = []  # List of dicts with file_path, row_idx, actual, expected, species
        errors = 0

        for file_path in sorted(txt_files):
            try:
                # Read content
                encoding_to_use = "utf-8"
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception:
                    with open(file_path, "r", encoding="utf-16") as f:
                        content = f.read()
                        encoding_to_use = "utf-16"

                lines = content.splitlines()
                if not lines:
                    continue

                header_line = lines[0]
                headers = [h.strip() for h in header_line.split("\t")]
                if "Annotation" not in headers:
                    continue

                annotation_idx = headers.index("Annotation")

                for row_idx, line in enumerate(lines[1:], start=2):
                    if not line.strip():
                        continue
                    columns = line.split("\t")
                    if len(columns) <= annotation_idx:
                        continue

                    annot = columns[annotation_idx].strip()
                    parts = [p.strip() for p in annot.split(",")]

                    if len(parts) < 4:
                        continue

                    field_1 = parts[0]
                    species_field = parts[3]

                    primates = ["hylobates", "pongo", "presbytis"]
                    has_monkey = any(p in species_field.lower() for p in primates)

                    # Rules:
                    # 1. If monkey is present, Field 1 must be "Target"
                    # 2. If monkey is NOT present, Field 1 must be "Not-Target"
                    expected_val = "Target" if has_monkey else "Not-Target"

                    if field_1.lower() != expected_val.lower():
                        mismatch_details.append({
                            'file': file_path,
                            'row': row_idx,
                            'actual': field_1,
                            'expected': expected_val,
                            'species': species_field
                        })

            except Exception as e:
                self.log_message(f"⚠️ Error checking '{os.path.basename(file_path)}': {e}")
                errors += 1

        self.btn_check_monkey_target.configure(state=tk.NORMAL, bg="#34495e")
        self.root.update_idletasks()

        if mismatch_details:
            self.log_message(f"\n❌ FOUND {len(mismatch_details)} MONKEY VS TARGET/NOT-TARGET MISMATCHES:")
            current_file = None
            for detail in mismatch_details:
                if detail['file'] != current_file:
                    current_file = detail['file']
                    self.log_message(f"  📂 File: {os.path.abspath(current_file)}")
                self.log_message(f"    - Row {detail['row']}: found '{detail['actual']}', expected '{detail['expected']}' (Species: '{detail['species']}')")
            
            unique_files = len(set(d['file'] for d in mismatch_details))
            messagebox.showwarning(
                "Monkey vs Target Mismatches Found",
                f"Found {len(mismatch_details)} row mismatches across {unique_files} files where the Target/Not-Target field did not match the presence of monkey species. Check log for details."
            )
        else:
            self.log_message("\n✅ Monkey vs Target check completed: All files are consistent!")
            messagebox.showinfo(
                "Monkey vs Target Check Completed",
                "All files are consistent (monkey present -> Target, monkey absent -> Not-Target)."
            )

    def check_extra_annotation_fields(self):
        target = self.target_dir.get().strip()
        if not os.path.exists(target):
            messagebox.showerror("Error", f"The directory '{target}' does not exist.")
            return

        # Scan for txt files
        txt_files = []
        if os.path.isfile(target):
            if target.endswith(".txt"):
                txt_files.append(target)
        else:
            if self.recurse_subfolders.get():
                for root, _, files in os.walk(target):
                    if "__pycache__" in root or "/." in root:
                        continue
                    for file in files:
                        if file.endswith(".txt"):
                            txt_files.append(os.path.join(root, file))
            else:
                for file in os.listdir(target):
                    if file.endswith(".txt"):
                        txt_files.append(os.path.join(target, file))

        if not txt_files:
            messagebox.showinfo("No Files", "No .txt files found to check.")
            return

        self.log_message(f"Starting annotation fields check (==6) on {len(txt_files)} files...")
        self.btn_check_extra_fields.configure(state=tk.DISABLED, bg=self.fg_muted)
        self.root.update_idletasks()

        mismatch_details = []  # List of dicts with file_path, row_idx, actual_count, content
        errors = 0

        for file_path in sorted(txt_files):
            try:
                # Read content
                encoding_to_use = "utf-8"
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception:
                    with open(file_path, "r", encoding="utf-16") as f:
                        content = f.read()
                        encoding_to_use = "utf-16"

                lines = content.splitlines()
                if not lines:
                    continue

                header_line = lines[0]
                headers = [h.strip() for h in header_line.split("\t")]
                if "Annotation" not in headers:
                    continue

                annotation_idx = headers.index("Annotation")

                for row_idx, line in enumerate(lines[1:], start=2):
                    if not line.strip():
                        continue
                    columns = line.split("\t")
                    if len(columns) <= annotation_idx:
                        continue

                    annot = columns[annotation_idx].strip()
                    parts = [p.strip() for p in annot.split(",")]

                    if len(parts) != 6:
                        mismatch_details.append({
                            'file': file_path,
                            'row': row_idx,
                            'actual_count': len(parts),
                            'content': annot
                        })

            except Exception as e:
                self.log_message(f"⚠️ Error checking '{os.path.basename(file_path)}': {e}")
                errors += 1

        self.btn_check_extra_fields.configure(state=tk.NORMAL, bg="#d35400")
        self.root.update_idletasks()

        if mismatch_details:
            self.log_message(f"\n❌ FOUND {len(mismatch_details)} ROWS NOT EQUAL TO 6 ANNOTATION FIELDS:")
            current_file = None
            for detail in mismatch_details:
                if detail['file'] != current_file:
                    current_file = detail['file']
                    self.log_message(f"  📂 File: {os.path.abspath(current_file)}")
                self.log_message(f"    - Row {detail['row']}: found {detail['actual_count']} fields (Content: '{detail['content']}')")
            
            unique_files = len(set(d['file'] for d in mismatch_details))
            messagebox.showwarning(
                "Annotation Field Mismatch Found",
                f"Found {len(mismatch_details)} rows across {unique_files} files containing a field count != 6 in the Annotation column. Check log for details."
            )
        else:
            self.log_message("\n✅ Annotation fields check completed: All files contain exactly 6 fields per row!")
            messagebox.showinfo(
                "Check Completed",
                "All files are consistent (all rows contain exactly 6 fields in the Annotation column)."
            )

    def fix_monkey_target_consistency(self):
        target = self.target_dir.get().strip()
        if not os.path.exists(target):
            messagebox.showerror("Error", f"The directory '{target}' does not exist.")
            return

        # Scan for txt files
        txt_files = []
        if os.path.isfile(target):
            if target.endswith(".txt"):
                txt_files.append(target)
        else:
            if self.recurse_subfolders.get():
                for root, _, files in os.walk(target):
                    if "__pycache__" in root or "/." in root:
                        continue
                    for file in files:
                        if file.endswith(".txt"):
                            txt_files.append(os.path.join(root, file))
            else:
                for file in os.listdir(target):
                    if file.endswith(".txt"):
                        txt_files.append(os.path.join(target, file))

        if not txt_files:
            messagebox.showinfo("No Files", "No .txt files found to check.")
            return

        self.log_message(f"Starting monkey vs target/not-target fix on {len(txt_files)} files...")
        self.btn_fix_monkey_target.configure(state=tk.DISABLED, bg=self.fg_muted)
        self.root.update_idletasks()

        modified_files = []
        errors = 0

        for file_path in sorted(txt_files):
            try:
                # Read content
                encoding_to_use = "utf-8"
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception:
                    with open(file_path, "r", encoding="utf-16") as f:
                        content = f.read()
                        encoding_to_use = "utf-16"

                lines = content.splitlines(keepends=True)
                if not lines:
                    continue

                header_line = lines[0]
                headers = [h.strip() for h in header_line.split("\t")]
                if "Annotation" not in headers:
                    continue

                annotation_idx = headers.index("Annotation")
                new_lines = [header_line]
                file_rows_modified = 0
                file_modified = False

                for line in lines[1:]:
                    if not line.strip():
                        new_lines.append(line)
                        continue
                    columns = line.split("\t")
                    if len(columns) <= annotation_idx:
                        new_lines.append(line)
                        continue

                    annot_raw = columns[annotation_idx]
                    annot = annot_raw.rstrip("\r\n")
                    parts = [p.strip() for p in annot.split(",")]

                    if len(parts) < 4:
                        new_lines.append(line)
                        continue

                    field_1 = parts[0]
                    species_field = parts[3]

                    primates = ["hylobates", "pongo", "presbytis"]
                    has_monkey = any(p in species_field.lower() for p in primates)

                    # Rules:
                    # 1. If monkey is present, Field 1 must be "Target"
                    # 2. If monkey is NOT present, Field 1 must be "Not-Target"
                    expected_val = "Target" if has_monkey else "Not-Target"

                    if field_1.lower() != expected_val.lower():
                        parts[0] = expected_val
                        new_annot = ", ".join(parts)

                        # Determine line ending
                        line_ending = ""
                        for ending in ["\r\n", "\n"]:
                            if line.endswith(ending):
                                line_ending = ending
                                break
                        if not line_ending:
                            line_ending = "\n"

                        # Clean columns of line endings
                        raw_cols = [col.rstrip("\r\n") for col in columns]
                        raw_cols[annotation_idx] = new_annot
                        new_line = "\t".join(raw_cols) + line_ending
                        new_lines.append(new_line)
                        
                        file_rows_modified += 1
                        file_modified = True
                    else:
                        new_lines.append(line)

                if file_modified:
                    # Write updated content back to the file
                    new_content = "".join(new_lines)
                    with open(file_path, "w", encoding=encoding_to_use) as f:
                        f.write(new_content)
                    modified_files.append(file_path)
                    self.log_message(f"✅ Fixed monkey vs target in '{os.path.basename(file_path)}' ({file_rows_modified} rows updated)")

            except Exception as e:
                self.log_message(f"⚠️ Error processing '{os.path.basename(file_path)}': {e}")
                errors += 1

        self.btn_fix_monkey_target.configure(state=tk.NORMAL, bg="#e74c3c")
        self.root.update_idletasks()

        if modified_files:
            self.log_message(f"\n⚡ FIXED {len(modified_files)} FILES (synced Target/Not-Target based on monkey presence):")
            for f in modified_files:
                self.log_message(f"  - {os.path.abspath(f)}")
            messagebox.showinfo(
                "Monkey vs Target Sync Completed",
                f"Fixed {len(modified_files)} files where the Target/Not-Target field did not match monkey presence. Check log for details."
            )
        else:
            self.log_message("\n✅ Monkey vs Target fix completed: All files are already consistent!")
            messagebox.showinfo(
                "Monkey vs Target Sync Completed",
                "All files are consistent (no files found requiring Target/Not-Target adjustment)."
            )

    def check_species_folders_consistency(self):
        target = self.target_dir.get().strip()
        if not os.path.exists(target):
            messagebox.showerror("Error", f"The directory '{target}' does not exist.")
            return

        # Scan for txt files
        txt_files = []
        if os.path.isfile(target):
            if target.endswith(".txt"):
                txt_files.append(target)
        else:
            if self.recurse_subfolders.get():
                for root, _, files in os.walk(target):
                    if "__pycache__" in root or "/." in root:
                        continue
                    for file in files:
                        if file.endswith(".txt"):
                            txt_files.append(os.path.join(root, file))
            else:
                for file in os.listdir(target):
                    if file.endswith(".txt"):
                        txt_files.append(os.path.join(target, file))

        if not txt_files:
            messagebox.showinfo("No Files", "No .txt files found to check.")
            return

        self.log_message(f"Starting Validation Set folder mismatch check on {len(txt_files)} files...")
        self.btn_check_species_folders.configure(state=tk.DISABLED, bg=self.fg_muted)
        self.root.update_idletasks()

        mismatch_details = []
        errors = 0

        for file_path in sorted(txt_files):
            try:
                # Read content
                encoding_to_use = "utf-8"
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception:
                    with open(file_path, "r", encoding="utf-16") as f:
                        content = f.read()
                        encoding_to_use = "utf-16"

                lines = content.splitlines()
                if not lines:
                    continue

                header_line = lines[0]
                headers = [h.strip() for h in header_line.split("\t")]
                if "Annotation" not in headers:
                    continue

                annotation_idx = headers.index("Annotation")
                
                # Determine expected categories from all rows in this selections file
                expected_categories = set()
                
                for row_idx, line in enumerate(lines[1:], start=2):
                    if not line.strip():
                        continue
                    columns = line.split("\t")
                    if len(columns) <= annotation_idx:
                        continue

                    annot = columns[annotation_idx].strip()
                    parts = [p.strip() for p in annot.split(",")]

                    if len(parts) < 4:
                        continue

                    species_field = parts[3].lower()
                    
                    if "hylobates" in species_field or "halobates" in species_field:
                        expected_categories.add("GIB")
                    if "pongo" in species_field:
                        expected_categories.add("ORR")
                    if "red leaf" in species_field:
                        expected_categories.add("RLM")

                # Get path components of the current file
                norm_path = os.path.abspath(file_path).replace("\\", "/")
                components = norm_path.split("/")
                
                # We determine if the actual path matches any expected folder
                if expected_categories:
                    # File must be under at least one of the expected folders (GIB, ORR, RLM)
                    actual_matched = [cat for cat in expected_categories if cat in components]
                    if not actual_matched:
                        mismatch_details.append({
                            'file': file_path,
                            'expected': "/".join(sorted(expected_categories)),
                            'actual_path': os.path.relpath(file_path, target) if not os.path.isfile(target) else os.path.basename(file_path)
                        })
                else:
                    # Expected to be in negative (Negative / Negatives)
                    has_negative = any("negative" in comp.lower() for comp in components)
                    if not has_negative:
                        mismatch_details.append({
                            'file': file_path,
                            'expected': "Negative",
                            'actual_path': os.path.relpath(file_path, target) if not os.path.isfile(target) else os.path.basename(file_path)
                        })

            except Exception as e:
                self.log_message(f"⚠️ Error checking '{os.path.basename(file_path)}': {e}")
                errors += 1

        self.btn_check_species_folders.configure(state=tk.NORMAL, bg="#9b59b6")
        self.root.update_idletasks()

        if mismatch_details:
            self.log_message(f"\n❌ FOUND {len(mismatch_details)} FOLDER LOCATION MISMATCHES:")
            for detail in mismatch_details:
                self.log_message(f"  📂 File: {detail['actual_path']}")
                self.log_message(f"    - Expected under category/folder: '{detail['expected']}'")
            
            messagebox.showwarning(
                "Folder Mismatches Found",
                f"Found {len(mismatch_details)} files that are not located under their correct species/negative directory structure. Check log for details."
            )
        else:
            self.log_message("\n✅ Folder mismatch check completed: All files are in their correct subfolders!")
            messagebox.showinfo(
                "Check Completed",
                "All files are in their correct folders (hylobates -> GIB, pongo -> ORR, red leaf -> RLM, none -> Negative)."
            )

def main():
    root = tk.Tk()
    app = AnnotationRuleReplacerApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
