#!/usr/bin/env python
"""Merge one run's inclusion (IC) and exclusion (EC) JSON outputs into a CSV.

Usage:
    python src/post_process.py output/multi_run/NCT04915612_IC_run_1_20261117_134421.json
    python src/post_process.py IC.json --ec EC.json -o merged.csv
    python src/post_process.py --all output/multi_run

If --ec is omitted it is derived by replacing "_IC_" with "_EC_" in the IC path.
If -o is omitted the CSV is written next to the IC file, named like the
summaries written by extract_w_instructor.py (summary_<id>_run_<n>_<timestamp>.csv).
--all merges every IC/EC pair in a directory into one long-format CSV
(Study, Run, Timestamp + the usual columns), default <DIR>/aggregated_results.csv.
"""
import argparse
import json
import os
import re
import sys

import pandas as pd

COLUMNS = ["Variable", "Exist_IC", "Value_IC", "Exist_EC", "Value_EC", "Reasoning_IC", "Reasoning_EC"]


def extract_ordered_dict(data, suffix):
    """Map each variable to its exist/value/reasoning entries, preserving order."""
    ordered_dict = {}
    for item in data:
        for key in item:
            if key.endswith("_exist"):
                var_name = key[: -len("_exist")]
                ordered_dict[var_name] = {
                    f"Exist_{suffix}": item.get(f"{var_name}_exist"),
                    f"Value_{suffix}": item.get(var_name),
                    f"Reasoning_{suffix}": item.get("reasoning"),
                }
                break
    return ordered_dict


def merge_ic_ec(ic_data, ec_data):
    """Return a DataFrame indexed by Variable: IC variables first, then EC-only ones."""
    ic_dict = extract_ordered_dict(ic_data, "IC")
    ec_dict = extract_ordered_dict(ec_data, "EC")
    all_vars = list(ic_dict) + [v for v in ec_dict if v not in ic_dict]

    rows = []
    for var in all_vars:
        ic, ec = ic_dict.get(var, {}), ec_dict.get(var, {})
        rows.append({
            "Variable": var,
            "Exist_IC": ic.get("Exist_IC"),
            "Value_IC": ic.get("Value_IC"),
            "Exist_EC": ec.get("Exist_EC"),
            "Value_EC": ec.get("Value_EC"),
            "Reasoning_IC": ic.get("Reasoning_IC"),
            "Reasoning_EC": ec.get("Reasoning_EC"),
        })
    return pd.DataFrame(rows, columns=COLUMNS).set_index("Variable")


def default_ec_path(ic_path):
    directory, name = os.path.split(ic_path)
    if "_IC_" not in name:
        raise ValueError("Cannot derive the EC file from the IC file name (no '_IC_'); pass --ec.")
    return os.path.join(directory, name.replace("_IC_", "_EC_", 1))


def default_output_path(ic_path):
    directory, name = os.path.split(ic_path)
    stem = os.path.splitext(name)[0]
    if "_IC_" in stem:
        study, rest = stem.split("_IC_", 1)
        return os.path.join(directory, f"summary_{study}_{rest}.csv")
    return os.path.join(directory, "merged_output.csv")


def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


IC_FILE_PATTERN = re.compile(r"^(?P<study>.+)_IC_run_(?P<run>\d+)_(?P<timestamp>\d{8}_\d{6})\.json$")


def aggregate_runs(directory):
    """Merge every IC/EC run pair in a directory into one long-format DataFrame.

    Adds Study, Run and Timestamp columns. IC files without a matching EC file
    are skipped with a warning.
    """
    frames = []
    for name in sorted(os.listdir(directory)):
        match = IC_FILE_PATTERN.match(name)
        if not match:
            continue
        ic_path = os.path.join(directory, name)
        ec_path = default_ec_path(ic_path)
        if not os.path.exists(ec_path):
            print(f"Warning: skipping {name}: missing {os.path.basename(ec_path)}", file=sys.stderr)
            continue
        df = merge_ic_ec(load_json(ic_path), load_json(ec_path)).reset_index()
        df.insert(0, "Timestamp", match["timestamp"])
        df.insert(0, "Run", int(match["run"]))
        df.insert(0, "Study", match["study"])
        frames.append(df)
    if not frames:
        raise ValueError(f"No IC/EC run pairs found in {directory}")
    return pd.concat(frames, ignore_index=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("ic", nargs="?", help="IC (inclusion) run JSON file")
    parser.add_argument("--ec", help="EC (exclusion) run JSON file; derived from the IC name if omitted")
    parser.add_argument("--all", metavar="DIR", help="aggregate every IC/EC run pair in DIR into one CSV")
    parser.add_argument("-o", "--output", help="output CSV path")
    args = parser.parse_args(argv)

    if bool(args.ic) == bool(args.all):
        parser.error("give either an IC file or --all DIR")

    try:
        if args.all:
            final_df = aggregate_runs(args.all)
            output_path = args.output or os.path.join(args.all, "aggregated_results.csv")
            final_df.to_csv(output_path, index=False)
            runs = final_df[["Study", "Run", "Timestamp"]].drop_duplicates().shape[0]
            print(f"Saved {len(final_df)} rows from {runs} runs to {output_path}")
            return 0

        ec_path = args.ec or default_ec_path(args.ic)
        final_df = merge_ic_ec(load_json(args.ic), load_json(ec_path))
    except (OSError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    output_path = args.output or default_output_path(args.ic)
    final_df.to_csv(output_path)
    print(final_df.head())
    print(f"Saved {len(final_df)} variables to {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
