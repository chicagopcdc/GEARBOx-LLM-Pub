import os
from dotenv import load_dotenv

import pandas as pd
from llm import initiate_llm as create_llm
from text_util import read_abstracts, clean_text
from exec_response_model import exec
from sheet_to_model import read_google_sheet, read_excel_file
from datetime import datetime
from enum import Enum
import json
from tqdm import tqdm
from collections import defaultdict, Counter

# Load environment variables from .env file
load_dotenv()

def initiate_llm():
    return create_llm(
        azure_deployment_setting="AZURE_OPENAI_API_ENGINE",
        temperature=0,
        max_retries=2,
    )

def filename_wo_extension(file_path):
    """Prints the filename without the directory and extension."""
    file_name_with_extension = os.path.basename(file_path)
    file_name, file_extension = os.path.splitext(file_name_with_extension)
    return file_name

N_REPEATS = int(os.environ.get('N_REPEATS', 1))

def extract_ordered_dict(data, suffix):
    ordered_dict = {}
    for item in data:
        for key in item:
            if key.endswith("_exist"):
                var_name = key.replace("_exist", "")
                ordered_dict[var_name] = {
                    f"Exist_{suffix}": item.get(f"{var_name}_exist"),
                    f"Value_{suffix}": item.get(var_name),
                    f"Reasoning_{suffix}": item.get("reasoning")
                }
                break
    return ordered_dict

def multi_run(item, in_client):
    file_name, inclusion_criteria, exclusion_criteria = item
    file_name = filename_wo_extension(file_name)

    clean_text_ic = clean_text(inclusion_criteria)
    clean_text_ec = clean_text(exclusion_criteria)

    OUTPUT_MULTIRUN_NAME= os.environ.get('OUTPUT_MULTIRUN_PATH')
    os.makedirs(OUTPUT_MULTIRUN_NAME, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    runs_ic, runs_ec = [], []

    for run in range(int(N_REPEATS)):
        print(f"Process run {run+1}: Inclusion Criteria")
        output_IC = exec(clean_text_ic, 'Inclusion', in_client)
        runs_ic.append(output_IC)
        # Save output_IC_list to JSON
        json_file_path = os.path.join(OUTPUT_MULTIRUN_NAME, f"{file_name}_IC_run_{run+1}_{timestamp}.json")
        with open(json_file_path, "w") as json_file:
            json.dump(output_IC, json_file, indent=4)
        
        print(f"Process run {run+1}: Exclusion Criteria")
        output_EC = exec(clean_text_ec, 'Exclusion', in_client)
        runs_ec.append(output_EC)
        # Save output_EC_list to JSON
        json_file_path = os.path.join(OUTPUT_MULTIRUN_NAME, f"{file_name}_EC_run_{run+1}_{timestamp}.json")
        with open(json_file_path, "w") as json_file:
            json.dump(output_EC, json_file, indent=4)
        
        ic_dict = extract_ordered_dict(output_IC, "IC")
        ec_dict = extract_ordered_dict(output_EC, "EC")
        all_vars = list(ic_dict.keys()) + [v for v in ec_dict.keys() if v not in ic_dict]
        rows = []
        for var in all_vars:
            row = {
                "Variable": var,
                "Exist_IC": ic_dict.get(var, {}).get("Exist_IC"),
                "Value_IC": ic_dict.get(var, {}).get("Value_IC"),
                "Exist_EC": ec_dict.get(var, {}).get("Exist_EC"),
                "Value_EC": ec_dict.get(var, {}).get("Value_EC"),
                "Reasoning_IC": ic_dict.get(var, {}).get("Reasoning_IC"),
                "Reasoning_EC": ec_dict.get(var, {}).get("Reasoning_EC")
            }
            rows.append(row)
        final_df = pd.DataFrame(rows).set_index("Variable")
        csv_file_path = os.path.join(OUTPUT_MULTIRUN_NAME, f"summary_{file_name}_run_{run+1}_{timestamp}.csv")
        final_df.to_csv(csv_file_path)

    return runs_ic, runs_ec
def flatten_run(run):
    """Merge a run's per-entity dicts into one {field: str(value)} dict."""
    flat = {}
    for entry in run:
        for key, value in entry.items():
            if key not in ("answer_facts", "reasoning"):
                flat[key] = str(value)
    return flat

def summarize_runs(all_runs):
    """Majority-vote summary over repeated runs.

    all_runs: list of runs, each a list of per-entity dicts such as
    {"age_min_exist": "Yes", "age_min": 0}.
    Returns (summary_df, best_run_number (1-based), best_run).
    """
    flat_runs = [flatten_run(run) for run in all_runs]
    n_runs = len(flat_runs)
    keys = list(dict.fromkeys(k for flat in flat_runs for k in flat))

    # Majority value of each *_exist field, then of each value field among
    # the runs that agree with the majority existence answer.
    target = {}
    consistency = {}
    for key in keys:
        if key.endswith("_exist"):
            candidates = [flat[key] for flat in flat_runs if key in flat]
        else:
            exist_key = f"{key}_exist"
            candidates = [
                flat[key] for flat in flat_runs
                if key in flat and flat.get(exist_key) == target.get(exist_key)
            ]
        if not candidates:
            continue
        value, count = Counter(candidates).most_common(1)[0]
        target[key] = value
        consistency[key] = round(count / n_runs, 3)

    summary_df = pd.DataFrame([
        {"Entity": key, "Most_Common_Value": target[key], "Consistency_Rate": consistency[key]}
        for key in target
    ])

    # Best run = the one agreeing with the most majority values (first on ties)
    scores = [sum(flat.get(k) == v for k, v in target.items()) for flat in flat_runs]
    best_index = scores.index(max(scores))
    return summary_df, best_index + 1, all_runs[best_index]

def output_to_df(output):
        # Convert to DataFrame
    rows = []
    for entry in output:
        for key, value in entry.items():
            if key.endswith("_exist"):
                entity = key.replace("_exist", "")
                exist = value
                value_key = entity
                facts = entry.get("answer_facts", [])
                rows.append({
                    "Entity": entity,
                    "Exist": exist,
                    "Value": entry.get(value_key, None),
                    "Facts": facts
                })

    df = pd.DataFrame(rows)
    return df

def all_runs_to_df(runs_ic, runs_ec):
    """Every run's IC and EC answers side by side, one row per (run, variable)."""
    rows = []
    for run_number, (run_ic, run_ec) in enumerate(zip(runs_ic, runs_ec), start=1):
        ic_dict = extract_ordered_dict(run_ic, "IC")
        ec_dict = extract_ordered_dict(run_ec, "EC")
        for var in list(ic_dict) + [v for v in ec_dict if v not in ic_dict]:
            ic, ec = ic_dict.get(var, {}), ec_dict.get(var, {})
            rows.append({
                "Run": run_number,
                "Variable": var,
                "Exist_IC": ic.get("Exist_IC"),
                "Value_IC": ic.get("Value_IC"),
                "Exist_EC": ec.get("Exist_EC"),
                "Value_EC": ec.get("Value_EC"),
            })
    return pd.DataFrame(rows, columns=["Run", "Variable", "Exist_IC", "Value_IC", "Exist_EC", "Value_EC"])

def export_results(summary_ic, summary_ec, best_run_idx_ic, best_run_idx_ec, final_output_ic, final_output_ec,
                   file_name, output_dir, runs_ic=None, runs_ec=None):

    output_dir = output_dir.rstrip(os.path.sep)
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_excel_path = os.path.join(output_dir, f"{file_name}_summary_output_{timestamp}.xlsx")

    # Outer join: an entity found by only one of IC/EC must not be dropped from the summary.
    summary = pd.merge(summary_ic, summary_ec, on="Entity", how="outer", suffixes=("_IC", "_EC"))
    final_output_ic = output_to_df(final_output_ic)
    final_output_ec = output_to_df(final_output_ec)

    # Write summary and final output as separate sheets
    with pd.ExcelWriter(output_excel_path) as writer:
        summary.to_excel(writer, sheet_name="Summary", index=False)
        # IC and EC pick their best run independently, so the same run number can win both:
        # the sheet names must differ or the second sheet overwrites the first.
        final_output_ic.to_excel(writer, sheet_name=f"Final_Output_IC_Run{best_run_idx_ic}", index=False)
        final_output_ec.to_excel(writer, sheet_name=f"Final_Output_EC_Run{best_run_idx_ec}", index=False)
        # Every run, not just the best one, so no output is lost from the workbook.
        if runs_ic is not None and runs_ec is not None:
            all_runs_to_df(runs_ic, runs_ec).to_excel(writer, sheet_name="All_Runs", index=False)

def main():
    in_client = initiate_llm()

    # Set input/output directories
    INPUT_DIR_NAME = os.environ.get('INPUT_DATA_PATH')
    OUTPUT_DIR_NAME = os.environ.get('OUTPUT_DATA_PATH')

    abstract_list = read_abstracts(INPUT_DIR_NAME)

    for item in tqdm(abstract_list, desc="Processing abstracts"):
        starttime = datetime.now()
        file_name = filename_wo_extension(item[0])

        print("\n----------------------------------------")
        print("Processing file:", file_name)
        print("Process started:", starttime.strftime("%Y-%m-%d %H:%M:%S"))

        # Run entity extraction multiple times
        runs_ic, runs_ec = multi_run(item, in_client)  # per-run JSONs are saved in OUTPUT_MULTIRUN_PATH

        if N_REPEATS > 1:
            summary_IC, best_run_idx_IC, best_output_IC = summarize_runs(runs_ic)
            summary_EC, best_run_idx_EC, best_output_EC = summarize_runs(runs_ec)
            print(f"Best run for Inclusion Criteria: {best_run_idx_IC}")
            print(f"Best run for Exclusion Criteria: {best_run_idx_EC}")

            # Export results
            export_results(summary_IC, summary_EC, best_run_idx_IC, best_run_idx_EC, best_output_IC, best_output_EC, file_name, OUTPUT_DIR_NAME,
                           runs_ic=runs_ic, runs_ec=runs_ec)

        endtime = datetime.now()
        time_elapsed = endtime - starttime
        print(f'Processing time for file: {file_name} - {str(time_elapsed)}')

if __name__ == "__main__":
    main()
