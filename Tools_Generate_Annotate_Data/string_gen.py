import tkinter as tk
from tkinter import ttk


class StringBuilderApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Metadata String Builder")
        self.root.geometry("850x700")
        self.root.configure(bg="#f5f5f7")

        # Custom Styling
        style = ttk.Style()
        style.theme_use("clam")
        
        # Base colors
        bg_main = "#f5f5f7"     # Light grey background
        bg_card = "#ffffff"     # White card background
        fg_dark = "#1d1d1f"     # Dark text
        fg_muted = "#86868b"    # Muted text
        accent_blue = "#007aff" # Premium macOS blue
        border_color = "#e5e5ea"# Subtle card borders
        
        # Configure styles
        style.configure(".", background=bg_main, foreground=fg_dark)
        
        # Frame styles
        style.configure("TFrame", background=bg_main)
        style.configure("Card.TFrame", background=bg_card)
        style.configure("Card.TLabelframe", background=bg_card, borderwidth=1, relief="solid", bordercolor=border_color, lightcolor=border_color, darkcolor=border_color)
        style.configure("Card.TLabelframe.Label", background=bg_card, font=("Helvetica Neue", 11, "bold"), foreground=fg_dark)
        
        # Label styles
        style.configure("TLabel", background=bg_main, font=("Helvetica Neue", 10), foreground=fg_dark)
        style.configure("Card.TLabel", background=bg_card, font=("Helvetica Neue", 10), foreground=fg_dark)
        style.configure("Header.TLabel", background=bg_main, font=("Helvetica Neue", 20, "bold"), foreground=fg_dark)
        style.configure("Subtitle.TLabel", background=bg_main, font=("Helvetica Neue", 11), foreground=fg_muted)
        
        # Checkbutton / Radiobutton styles
        style.configure("TCheckbutton", background=bg_card, font=("Helvetica Neue", 10), foreground=fg_dark)
        style.configure("TRadiobutton", background=bg_card, font=("Helvetica Neue", 10), foreground=fg_dark)
        
        # Entry style
        style.configure("TEntry", fieldbackground=bg_card, foreground=fg_dark, font=("Helvetica Neue", 10))

        # ----------------------------------------------------
        # BOTTOM OUTPUT & ACTION AREA (pinned to the bottom of the window)
        # ----------------------------------------------------
        output_frame = ttk.LabelFrame(self.root, text=" Generated Output String ", padding=15, style="Card.TLabelframe")
        output_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=20, pady=(0, 20))

        # Determine macOS hand cursor name vs other OS hand cursor name
        cursor_type = "pointinghand" if self.root.tk.call("tk", "windowingsystem") == "aqua" else "hand2"

        self.copy_btn = tk.Label(
            output_frame,
            text="📋 Copy to Clipboard",
            font=("Helvetica Neue", 10, "bold"),
            bg=accent_blue,
            fg="white",
            padx=15,
            pady=8,
            cursor=cursor_type,
            relief="flat",
        )
        self.copy_btn.pack(side=tk.RIGHT)
        
        # Bind hover effects
        self.copy_btn.bind("<Enter>", lambda e: self.copy_btn.configure(bg="#0056b3"))
        self.copy_btn.bind("<Leave>", lambda e: self.copy_btn.configure(bg=accent_blue))
        self.copy_btn.bind("<Button-1>", lambda e: self.copy_to_clipboard())

        self.output_text = tk.Text(
            output_frame,
            font=("Courier New", 11, "bold"),
            foreground="#0066cc",
            bg="white",
            height=7,
            width=1,
            wrap=tk.WORD,
            relief="flat",
            borderwidth=1,
            highlightbackground=border_color,
            highlightcolor=accent_blue,
            highlightthickness=1,
            padx=8,
            pady=8,
        )
        self.output_text.pack(fill=tk.X, side=tk.LEFT, expand=True, padx=(0, 10))
        self.output_text.bind("<Configure>", lambda e: self.adjust_height())
        self.output_text.bind("<KeyRelease>", lambda e: self.adjust_height())

        # Main Scrollable Canvas Container (for smaller screens)
        container = ttk.Frame(self.root)
        container.pack(fill=tk.BOTH, expand=True)

        canvas = tk.Canvas(container, bg=bg_main, highlightthickness=0)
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

        # ----------------------------------------------------
        # HEADER SECTION
        # ----------------------------------------------------
        header_frame = ttk.Frame(main_frame, padding=(0, 0, 0, 15))
        header_frame.pack(fill=tk.X)
        
        ttk.Label(
            header_frame,
            text="🛠️ Metadata String Builder",
            style="Header.TLabel"
        ).pack(anchor=tk.W)
        
        ttk.Label(
            header_frame,
            text="Construct consistent file naming and description strings by selecting the status variables below.",
            style="Subtitle.TLabel"
        ).pack(anchor=tk.W, pady=(4, 0))

        # ----------------------------------------------------
        # FIELD 1: Target (Radio Buttons)
        # ----------------------------------------------------
        f1_frame = ttk.LabelFrame(main_frame, text=" 1. Target Status ", padding=12, style="Card.TLabelframe")
        f1_frame.pack(fill=tk.X, pady=8)

        self.target_var = tk.StringVar(value="Target")
        ttk.Radiobutton(
            f1_frame,
            text="Target",
            variable=self.target_var,
            value="Target",
            command=self.update_output,
        ).pack(side=tk.LEFT, padx=20, pady=5)
        ttk.Radiobutton(
            f1_frame,
            text="Not-Target",
            variable=self.target_var,
            value="Not-Target",
            command=self.update_output,
        ).pack(side=tk.LEFT, padx=20, pady=5)

        # ----------------------------------------------------
        # FIELD 2: Abiotic (Conditional Checklist)
        # ----------------------------------------------------
        f2_frame = ttk.LabelFrame(main_frame, text=" 2. Abiotic Sources: Rain? River?", padding=12, style="Card.TLabelframe")
        f2_frame.pack(fill=tk.X, pady=8)

        self.abiotic_mode = tk.StringVar(value="NA")
        ttk.Radiobutton(
            f2_frame,
            text="NA",
            variable=self.abiotic_mode,
            value="NA",
            command=self.toggle_abiotic,
        ).pack(anchor=tk.W, pady=2)
        ttk.Radiobutton(
            f2_frame,
            text="Abiotic_",
            variable=self.abiotic_mode,
            value="Abiotic_",
            command=self.toggle_abiotic,
        ).pack(anchor=tk.W, pady=2)

        self.abiotic_sub_frame = ttk.Frame(f2_frame, padding=(20, 5), style="Card.TFrame")
        self.abiotic_sub_frame.pack(fill=tk.X, anchor=tk.W)

        self.abiotic_options = [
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
        self.abiotic_vars = {}
        for idx, opt in enumerate(self.abiotic_options):
            var = tk.BooleanVar(value=False)
            self.abiotic_vars[opt] = var
            cb = ttk.Checkbutton(
                self.abiotic_sub_frame, text=opt, variable=var, command=self.update_output
            )
            cb.grid(row=idx // 3, column=idx % 3, sticky=tk.W, padx=10, pady=4)

        # ----------------------------------------------------
        # FIELD 3: Biotic (Conditional Checklist)
        # ----------------------------------------------------
        f3_frame = ttk.LabelFrame(main_frame, text=" 3. Biotic Sources ", padding=12, style="Card.TLabelframe")
        f3_frame.pack(fill=tk.X, pady=8)

        self.biotic_mode = tk.StringVar(value="NA")
        ttk.Radiobutton(
            f3_frame,
            text="NA",
            variable=self.biotic_mode,
            value="NA",
            command=self.toggle_biotic,
        ).pack(anchor=tk.W, pady=2)
        ttk.Radiobutton(
            f3_frame,
            text="Biotic_",
            variable=self.biotic_mode,
            value="Biotic_",
            command=self.toggle_biotic,
        ).pack(anchor=tk.W, pady=2)

        self.biotic_sub_frame = ttk.Frame(f3_frame, padding=(20, 5), style="Card.TFrame")
        self.biotic_sub_frame.pack(fill=tk.X, anchor=tk.W)

        self.biotic_options = [
            "Biotic Insect",
            "Biotic Bird",
            "Biotic Mammal",
            "Biotic Human",
            "Biotic Amphibian",
            "Biotic Unknown",
        ]
        self.biotic_vars = {}
        for idx, opt in enumerate(self.biotic_options):
            var = tk.BooleanVar(value=False)
            self.biotic_vars[opt] = var
            cb = ttk.Checkbutton(
                self.biotic_sub_frame, text=opt, variable=var, command=self.update_output
            )
            cb.grid(row=idx // 3, column=idx % 3, sticky=tk.W, padx=10, pady=4)

        # ----------------------------------------------------
        # FIELD 4: Species (Unconditional Checklist)
        # ----------------------------------------------------
        f4_frame = ttk.LabelFrame(main_frame, text=" 4. Species List ", padding=12, style="Card.TLabelframe")
        f4_frame.pack(fill=tk.X, pady=8)

        self.species_options = [
            "Hylobates albibarbis_Bornean white-bearded gibbon",
            "Presbytis rubicunda_Red leaf monkey",
            "Pongo pygmaeus wurmbii_Bornean orangutan",
            "Unknown Bird",
            "Unknown Amphibian",
            "Unknown Mammal"
        ]
        self.species_vars = {}
        for idx, opt in enumerate(self.species_options):
            var = tk.BooleanVar(value=False)
            self.species_vars[opt] = var
            cb = ttk.Checkbutton(f4_frame, text=opt, variable=var, command=self.update_output)
            cb.pack(anchor=tk.W, padx=5, pady=4)

        # ----------------------------------------------------
        # FIELD 5: Noise (Hybrid Preset & Custom Text)
        # ----------------------------------------------------
        f5_frame = ttk.LabelFrame(main_frame, text=" 5. Noise Environment ", padding=12, style="Card.TLabelframe")
        f5_frame.pack(fill=tk.X, pady=8)

        self.noise_preset = tk.StringVar(value="")
        # Radio button presets
        for opt in ["Noisy", "Overlap", "Quiet"]:
            ttk.Radiobutton(
                f5_frame,
                text=opt,
                variable=self.noise_preset,
                value=opt,
                command=self.clear_custom_noise,
            ).pack(side=tk.LEFT, padx=15, pady=5)

        # Custom text entry field
        ttk.Label(f5_frame, text="Or Type Custom:", style="Card.TLabel").pack(side=tk.LEFT, padx=(20, 5), pady=5)
        self.custom_noise_var = tk.StringVar()
        self.custom_noise_var.trace_add("write", lambda *args: self.handle_custom_noise_type())
        self.noise_entry = ttk.Entry(f5_frame, textvariable=self.custom_noise_var, width=25)
        self.noise_entry.pack(side=tk.LEFT, padx=5, pady=5)

        # Clear button for field 5
        ttk.Button(f5_frame, text="Clear Field", command=self.reset_field_5).pack(
            side=tk.RIGHT, padx=5, pady=5
        )

        # ----------------------------------------------------
        # FIELD 6: Notes (Free Text Input)
        # ----------------------------------------------------
        f6_frame = ttk.LabelFrame(main_frame, text=" 6. Additional Notes ", padding=12, style="Card.TLabelframe")
        f6_frame.pack(fill=tk.X, pady=8)

        self.notes_var = tk.StringVar()
        self.notes_var.trace_add("write", lambda *args: self.update_output())
        ttk.Entry(f6_frame, textvariable=self.notes_var).pack(fill=tk.X, padx=5, pady=5)

        # Initialize UI elements state
        self.toggle_abiotic()
        self.toggle_biotic()
        self.update_output()

    # --- Logic Controls ---

    def toggle_abiotic(self):
        """Enable/Disable Abiotic Checklist sub-options based on selection."""
        if self.abiotic_mode.get() == "Abiotic_":
            for child in self.abiotic_sub_frame.winfo_children():
                child.configure(state="normal")
        else:
            for opt, var in self.abiotic_vars.items():
                var.set(False)
            for child in self.abiotic_sub_frame.winfo_children():
                child.configure(state="disabled")
        self.update_output()

    def toggle_biotic(self):
        """Enable/Disable Biotic Checklist sub-options based on selection."""
        if self.biotic_mode.get() == "Biotic_":
            for child in self.biotic_sub_frame.winfo_children():
                child.configure(state="normal")
        else:
            for opt, var in self.biotic_vars.items():
                var.set(False)
            for child in self.biotic_sub_frame.winfo_children():
                child.configure(state="disabled")
        self.update_output()

    def handle_custom_noise_type(self):
        """If user starts typing a custom noise, clear the preset radio selections."""
        if self.custom_noise_var.get().strip():
            self.noise_preset.set("")
        self.update_output()

    def clear_custom_noise(self):
        """If user selects a preset radio button, wipe the custom text box clean."""
        self.custom_noise_var.set("")
        self.update_output()

    def reset_field_5(self):
        """Resets field 5 back to its default state."""
        self.noise_preset.set("")
        self.custom_noise_var.set("")
        self.update_output()

    # --- String Assembly ---

    def update_output(self):
        """Collects selections from all 6 fields and renders the comma-separated string."""
        parts = []

        # 1. Target
        parts.append(self.target_var.get())

        # 2. Abiotic
        if self.abiotic_mode.get() == "Abiotic_":
            selected_abiotic = [
                opt for opt in self.abiotic_options if self.abiotic_vars[opt].get()
            ]
            if selected_abiotic:
                parts.append(f"Abiotic_{'_'.join(selected_abiotic)}")
            else:
                parts.append("Abiotic_")
        else:
            parts.append("NA")

        # 3. Biotic
        if self.biotic_mode.get() == "Biotic_":
            selected_biotic = [opt for opt in self.biotic_options if self.biotic_vars[opt].get()]
            if selected_biotic:
                parts.append(f"Biotic_{'_'.join(selected_biotic)}")
            else:
                parts.append("Biotic_")
        else:
            parts.append("NA")

        # 4. Species
        selected_species = [opt for opt in self.species_options if self.species_vars[opt].get()]
        if selected_species:
            parts.append("_".join(selected_species))
        else:
            parts.append("NA")

        # 5. Noise
        custom_noise = self.custom_noise_var.get().strip()
        preset_noise = self.noise_preset.get()
        if custom_noise:
            parts.append(custom_noise)
        elif preset_noise:
            parts.append(preset_noise)
        else:
            parts.append("NA")

        # 6. Notes
        notes = self.notes_var.get().strip()
        if notes:
            parts.append(notes)
        else:
            parts.append("NA")

        # Join everything into the final string
        final_string = ", ".join(parts)

        # Push to the output textbox
        self.output_text.delete("1.0", tk.END)
        self.output_text.insert("1.0", final_string)
        self.root.after(10, self.adjust_height)

    def adjust_height(self, event=None):
        """Adjust the height of the text box dynamically based on wrapped line count."""
        self.root.update_idletasks()
        # If the widget is not mapped yet, default to 5 lines
        if not self.output_text.winfo_ismapped():
            new_height = 7
        else:
            try:
                res = self.output_text.count("1.0", "end - 1c", "displaylines")
                lines = res[0] if res else 1
            except Exception:
                lines = 1
            new_height = max(7, lines)
        
        if int(self.output_text.cget("height")) != new_height:
            self.output_text.configure(height=new_height)

    def copy_to_clipboard(self):
        """Copies the constructed text directly to the system clipboard."""
        self.root.clipboard_clear()
        self.root.clipboard_append(self.output_text.get("1.0", "end - 1c"))
        
        # Provide visual feedback
        self.copy_btn.configure(text="Copied! ✓", bg="#34c759") # Success green color
        
        # Temporarily change hover binds to keep green hover color
        self.copy_btn.bind("<Enter>", lambda e: self.copy_btn.configure(bg="#28a745"))
        self.copy_btn.bind("<Leave>", lambda e: self.copy_btn.configure(bg="#34c759"))
        
        # Revert back after 1500ms
        self.root.after(1500, self.revert_copy_button)

    def revert_copy_button(self):
        """Revert the copy button back to its normal state."""
        self.copy_btn.configure(text="📋 Copy to Clipboard", bg="#007aff")
        self.copy_btn.bind("<Enter>", lambda e: self.copy_btn.configure(bg="#0056b3"))
        self.copy_btn.bind("<Leave>", lambda e: self.copy_btn.configure(bg="#007aff"))


if __name__ == "__main__":
    root = tk.Tk()
    app = StringBuilderApp(root)
    root.mainloop()