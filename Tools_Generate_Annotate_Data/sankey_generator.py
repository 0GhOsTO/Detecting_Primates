#!/usr/bin/env python3
"""
Sankey Diagram Generator for Annotation Columns
Reads aggregated selections CSV, filters for View == 'Waveform 1',
groups low-frequency nodes for readability, cleans prefixes, and
generates a premium, interactive Plotly Sankey diagram saved as HTML.
"""

import os
import sys
import argparse
import pandas as pd
import plotly.graph_objects as go

# ANSI Terminal Colors
COLOR_RESET = "\033[0m"
COLOR_BOLD = "\033[1m"
COLOR_GREEN = "\033[32m"
COLOR_RED = "\033[31m"
COLOR_YELLOW = "\033[33m"
COLOR_CYAN = "\033[36m"

def clean_annotation_value(val, col_name, clean_prefixes=True):
    """
    Cleans up redundant prefixes and formatting in annotations.
    For the Species column, applies specific grouping rules:
      - ORR (if Orangutan/Pongo is present)
      - RLM (if Red Leaf/Presbytis is present)
      - GIBB (if Gibbon/Hylobates is present)
      - More than one (if multiple of these monkeys are present)
      - OTHER (if other species are present, but no target monkeys)
      - NA (if the value is NA)
    """
    if pd.isna(val) or not str(val).strip() or str(val).upper() == "NA":
        return "NA"
    
    val_str = str(val).strip()
    val_lower = val_str.lower()
    
    # 1. Custom grouping for Species column
    if col_name == "Species":
        has_orr = "pongo" in val_lower or "orangutan" in val_lower
        has_rlm = "red leaf" in val_lower or "presbytis" in val_lower or "redleaf" in val_lower
        has_gibb = "gibbon" in val_lower or "hylobates" in val_lower
        
        num_monkeys = sum([has_orr, has_rlm, has_gibb])
        
        if num_monkeys > 1:
            return "More than one"
        elif has_orr:
            return "ORR"
        elif has_rlm:
            return "RLM"
        elif has_gibb:
            return "GIBB"
        else:
            return "OTHER"
            
    # 2. General prefix cleaning for other columns
    if not clean_prefixes:
        return val_str
        
    # Clean Abiotic prefixes
    if val_str.startswith("Abiotic_Abiotic "):
        val_str = val_str[len("Abiotic_Abiotic "):]
    elif val_str.startswith("Abiotic_"):
        val_str = val_str[len("Abiotic_"):]
        
    # Clean Biotic prefixes
    if val_str.startswith("Biotic_Biotic "):
        val_str = val_str[len("Biotic_Biotic "):]
    elif val_str.startswith("Biotic_"):
        val_str = val_str[len("Biotic_"):]
        
    # Clean extra underscores in general
    val_str = val_str.replace("_", " & ")
    
    return val_str

def get_stage_color(stage_idx, theme="light", alpha=0.8):
    """
    Returns a distinct, vibrant color scheme for each stage/column of the Sankey diagram.
    The lightness is adjusted to maintain contrast depending on whether theme is light or dark.
    """
    # Adjust lightness based on light/dark backgrounds
    lightness = 42 if theme == "light" else 58
    
    colors = [
        f"hsla(210, 80%, {lightness}%, {alpha})",    # Target: Vibrant Blue
        f"hsla(30, 85%, {lightness}%, {alpha})",     # Abiotic: Orange
        f"hsla(140, 68%, {lightness-5}%, {alpha})",  # Biotic: Forest Green
        f"hsla(180, 75%, {lightness}%, {alpha})",    # Species: Cool Teal
        f"hsla(280, 75%, {lightness}%, {alpha})",    # Noise: Amethyst Purple
        f"hsla(0, 70%, {lightness}%, {alpha})"       # Notes: Coral Red
    ]
    if stage_idx < len(colors):
        return colors[stage_idx]
    return f"hsla(230, 15%, {lightness}%, {alpha})"

def main():
    parser = argparse.ArgumentParser(
        description="Generate an interactive Sankey diagram of annotation flows."
    )
    parser.add_argument(
        "--csv",
        type=str,
        default="aggregated_selections.csv",
        help="Path to the aggregated selections CSV file (default: aggregated_selections.csv)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="sankey_diagram.html",
        help="Path where the output HTML file should be saved (default: sankey_diagram.html)"
    )
    parser.add_argument(
        "--columns",
        type=str,
        default="Target,Abiotic,Biotic,Species",
        help="Comma-separated list of columns to include in the flow (default: Target,Abiotic,Biotic,Species)"
    )
    parser.add_argument(
        "--theme",
        type=str,
        default="light",
        choices=["light", "dark"],
        help="Theme of the generated Sankey diagram (default: light)"
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=10,
        help="Keep top N frequent values per column, group remainder as 'Other' (default: 10, set to 0 to disable)"
    )
    parser.add_argument(
        "--min-count",
        type=int,
        default=5,
        help="Group values appearing fewer than this number of times as 'Other' (default: 5, set to 0 to disable)"
    )
    parser.add_argument(
        "--no-clean",
        action="store_true",
        help="Do not clean redundant prefixes from annotations"
    )
    parser.add_argument(
        "--title",
        type=str,
        default="Acoustic Annotations Flow (Waveform 1 Selections)",
        help="Title of the generated Sankey diagram"
    )
    
    args = parser.parse_args()
    
    if not os.path.exists(args.csv):
        print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} CSV file '{args.csv}' not found.")
        sys.exit(1)
        
    print(f"{COLOR_CYAN}{COLOR_BOLD}=== Sankey Diagram Generator ==={COLOR_RESET}")
    print(f"Reading file: {os.path.abspath(args.csv)}")
    print(f"Theme: {args.theme.upper()}")
    print(f"Columns: {args.columns}")
    
    # Load and filter
    try:
        df = pd.read_csv(args.csv)
    except Exception as e:
        print(f"{COLOR_RED}{COLOR_BOLD}Error reading CSV:{COLOR_RESET} {e}")
        sys.exit(1)
        
    # Check required columns
    required_cols = [c.strip() for c in args.columns.split(",")]
    for col in required_cols:
        if col not in df.columns:
            # Try to see if it is in lowercase or space variation
            found = False
            for real_col in df.columns:
                if real_col.strip().lower() == col.lower():
                    # Map it
                    df.rename(columns={real_col: col}, inplace=True)
                    found = True
                    break
            if not found:
                print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} Required column '{col}' not found in CSV.")
                print(f"Available columns: {list(df.columns)}")
                sys.exit(1)
                
    if "View" not in df.columns:
        print(f"{COLOR_YELLOW}Warning:{COLOR_RESET} 'View' column not found. Processing all rows without filtering.")
        filtered_df = df.copy()
    else:
        # Filter for Waveform 1
        filtered_df = df[df["View"].str.strip() == "Waveform 1"].copy()
        print(f"Filtered for View == 'Waveform 1'. Rows remaining: {len(filtered_df)} (out of {len(df)})")
        
    if len(filtered_df) == 0:
        print(f"{COLOR_RED}{COLOR_BOLD}Error:{COLOR_RESET} No rows found with View == 'Waveform 1'.")
        sys.exit(1)
        
    # Clean, parse and custom abbreviate columns
    clean_prefixes = not args.no_clean
    for col in required_cols:
        filtered_df[col] = filtered_df[col].apply(lambda x: clean_annotation_value(x, col, clean_prefixes))
        
    # Group low frequency categories to keep the diagram readable
    for col in required_cols:
        # Skip custom grouped column
        if col == "Species":
            continue
            
        val_counts = filtered_df[col].value_counts()
        
        # Determine items to group
        to_group = set()
        
        # 1. Group items below min-count
        if args.min_count > 0:
            low_freq = val_counts[val_counts < args.min_count].index
            to_group.update(low_freq)
            
        # 2. Group items outside top-n
        if args.top_n > 0 and len(val_counts) > args.top_n:
            # Sort to get top N
            top_items = val_counts.head(args.top_n).index
            outside_top = val_counts.index.difference(top_items)
            to_group.update(outside_top)
            
        # Do not group "NA" into "Other"
        to_group.discard("NA")
        
        if to_group:
            print(f"Grouping {len(to_group)} low-frequency values in '{col}' as 'Other'")
            filtered_df[col] = filtered_df[col].apply(lambda x: f"Other {col}" if x in to_group else x)
            
    # Set theme colors
    if args.theme == "dark":
        paper_bg = "#111111"
        font_color = "#cccccc"
        title_color = "#eeeeee"
        node_alpha = 0.85
        link_alpha = 0.35
    else:
        paper_bg = "#ffffff"
        font_color = "#222222"
        title_color = "#111111"
        node_alpha = 0.90
        link_alpha = 0.30
        
    # Build unique nodes list
    # Because identical labels in different columns must remain distinct nodes in the Sankey layout,
    # we identify nodes by (column_name, value_string).
    node_map = {}  # (col, val) -> integer index
    node_labels = []
    node_colors = []
    
    for stage_idx, col in enumerate(required_cols):
        # Unique values in this column
        unique_vals = sorted(filtered_df[col].unique())
        
        # Consistent ordering of special categories
        if col == "Species":
            # Order them logically: ORR, RLM, GIBB, More than one, OTHER, NA
            custom_order = ["ORR", "RLM", "GIBB", "More than one", "OTHER", "NA"]
            unique_vals = [o for o in custom_order if o in unique_vals] + [v for v in unique_vals if v not in custom_order]
        else:
            if f"Other {col}" in unique_vals:
                unique_vals.remove(f"Other {col}")
                unique_vals.append(f"Other {col}")
            if "NA" in unique_vals:
                unique_vals.remove("NA")
                unique_vals.append("NA")
            
        # Add to nodes list
        for val in unique_vals:
            node_key = (col, val)
            if node_key not in node_map:
                node_map[node_key] = len(node_labels)
                node_labels.append(val)
                node_colors.append(get_stage_color(stage_idx, theme=args.theme, alpha=node_alpha))
                
    # Build links list
    sources = []
    targets = []
    values = []
    link_colors = []
    
    # Calculate flows between adjacent stages
    for stage_idx in range(len(required_cols) - 1):
        col1 = required_cols[stage_idx]
        col2 = required_cols[stage_idx + 1]
        
        # Group by the pair of columns and get counts
        flow_counts = filtered_df.groupby([col1, col2]).size().reset_index(name="count")
        
        for _, row in flow_counts.iterrows():
            val1 = row[col1]
            val2 = row[col2]
            count = row["count"]
            
            src_idx = node_map[(col1, val1)]
            tgt_idx = node_map[(col2, val2)]
            
            sources.append(src_idx)
            targets.append(tgt_idx)
            values.append(count)
            # Link color matches the source node color but is highly transparent
            link_colors.append(get_stage_color(stage_idx, theme=args.theme, alpha=link_alpha))
            
    # Create the plotly Sankey figure
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=20,
            thickness=22,
            line=dict(color="rgba(0,0,0,0.15)", width=0.5),
            label=node_labels,
            color=node_colors,
            hovertemplate='Node: <b>%{label}</b><br>Total Flow Count: <b>%{value}</b><extra></extra>'
        ),
        link=dict(
            source=sources,
            target=targets,
            value=values,
            color=link_colors,
            hovertemplate='Flow: <b>%{source.label}</b> &rarr; <b>%{target.label}</b><br>Count: <b>%{value}</b><extra></extra>'
        )
    )])
    
    # Set premium layout
    fig.update_layout(
        title=dict(
            text=args.title,
            font=dict(size=20, family="Arial, sans-serif", color=title_color),
            x=0.05,
            y=0.95
        ),
        font=dict(size=12, family="Arial, sans-serif", color=font_color),
        paper_bgcolor=paper_bg,
        plot_bgcolor=paper_bg,
        margin=dict(l=40, r=40, t=80, b=40)
    )
    
    # Write to HTML
    output_path = os.path.abspath(args.output)
    try:
        fig.write_html(output_path, include_plotlyjs="cdn")
        print(f"\n{COLOR_GREEN}{COLOR_BOLD}Success!{COLOR_RESET} Sankey diagram generated and saved to:")
        print(f"  {output_path}")
        print(f"\nCreated {len(node_labels)} nodes and {len(sources)} unique flows.")
        print(f"You can open this HTML file in any browser to interact with the diagram.")
    except Exception as e:
        print(f"{COLOR_RED}{COLOR_BOLD}Error writing output HTML:{COLOR_RESET} {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
