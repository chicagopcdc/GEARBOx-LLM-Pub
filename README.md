# GEARBOx LLM

## Prerequisites

### Python virtual environment

Use Python 3.12 and, from the project root, create and activate a virtual
environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

If `.venv` already exists with a different Python version, create and activate
a separate environment instead of reusing it:

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

The [`requirements.txt`](./requirements.txt) file lists direct application and
example dependencies; transitive dependencies are resolved by pip. Reactivate
your chosen environment in each new terminal, and run `deactivate` when
finished. Both `.venv` and `venv` are ignored by Git.

### Credentials

Copy `.env.example` to `.env` if needed, fill in the credentials you use, and
run `source .env` from the project root. The shell scripts configure their
data-source and input/output settings separately.

### Choose an LLM provider

The extraction scripts support Azure OpenAI and the standard OpenAI API.
Set `OPENAI_PROVIDER` in `.env` to `azure` or `openai`. If unset, it defaults
to `azure` for existing configurations. Run `source .env` after editing it.

### OpenAI API

For tools that use the standard OpenAI API, create an API key in the
[OpenAI platform](https://platform.openai.com/api-keys) and add it to a
`.env` file in the project root:

```bash
export OPENAI_PROVIDER="openai"
export OPENAI_API_KEY="[YOUR_OPENAI_API_KEY]"
export OPENAI_MODEL="[YOUR_OPENAI_MODEL]"
export OPENAI_REASONING_EFFORT="none"
```

Use a model available to your OpenAI account that supports the structured
outputs required by the extraction task. `OPENAI_REASONING_EFFORT` is optional;
reasoning models such as `gpt-6-luna` reject function tools (which `instructor`
uses) on chat completions unless it is `none`. Remove it for models that don't
accept the parameter.

### Azure OpenAI

- Set these values in `.env` for access to Azure OpenAI:

```bash
export OPENAI_PROVIDER="azure"
export AZURE_OPENAI_API_KEY="[YOUR_API_KEY_VALUE]"
export AZURE_OPENAI_API_ENDPOINT="[YOUR_AZURE_API_ENDPOINT]"
export AZURE_OPENAI_API_ENGINE="[YOUR_AZURE_DEPLOYMENT_NAME]"
export AZURE_OPENAI_API_DEPLOYMENT="gpt-4o"
export AZURE_OPENAI_API_MODEL="gpt-4o"
export AZURE_OPENAI_API_VERSION="2024-05-01-preview"
```

For Azure, use the appropriate deployment name for
`AZURE_OPENAI_API_ENGINE` (used by the extraction script) and
`AZURE_OPENAI_API_DEPLOYMENT` (used by the separate LLM helper).
`AZURE_OPENAI_API_MODEL` is passed as the model parameter; Azure commonly
expects the deployment name there as well.

- `source .env` to load environmental variables on your local system
- Keep API keys private and do not commit `.env`; it is ignored by Git.
- Python libraries required for the GEARBOx LLM task are listed in [`requirements.txt`](./requirements.txt)
- `openai`, `instructor`, and `pydantic` are core libraries.
- Google Sheets API

## Access Google Sheet with Sheets API

The quickstart and the application use a service account with read-only
Google Sheets access. They do not use browser OAuth or `token.json`.

1. Enable the Google Sheets API in your Google Cloud project.
2. Create a service account, then create and download a JSON key if your
   organization's policy permits keys.
3. Share the spreadsheet with the service account's email address as a
   viewer.
4. Store the key outside the repository and restrict access to it. Set the
   absolute path in `.env` and run `source .env`:

   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS="/absolute/path/to/service-account-key.json"
   ```

5. Test access to the sample spreadsheet:

   ```bash
   python google_drive_quickstart.py
   ```

The sample spreadsheet ID and range are configured in the quickstart. Grant
access to the service account for any other sheet the application reads.
Never commit or share the key. An existing OAuth `credentials.json` is not a
service account key and cannot be used here. If you have an old `token.json`,
it is no longer used.

To generate models from Google Sheets, set `DATA_SOURCE=google_sheet` in
[`generate_response_model.sh`](./generate_response_model.sh) (it currently
selects a local Excel file), and configure the spreadsheet ID and range there.

See reference: [Google Sheets API Overview](https://developers.google.com/sheets/api/reference/rest)

## Generate response models from the GEARBOx knowledge base

The inclusion/exclusion response models (`src/Response_Model_IC.py` and
`src/Response_Model_EC.py`) are generated from the GEARBOx knowledge base, either
from the local Excel file or from the Google Sheet. The sheet needs the columns
`Parameter Name`, `Type`, `Description`, `Examples` and `Enum`; other columns
(such as the leading `Category`) are ignored.

- Update the variables in [`generate_response_model.sh`](./generate_response_model.sh):

```bash
export DATA_SOURCE="local_file"          # or "google_sheet"

# DATA_SOURCE="google_sheet"
export GOOGLE_SPREADSHEET_ID="[YOUR_SPREADSHEET_ID]"
export GOOGLE_RANGE_NAME="'GEARBOx v6'!A1:G113"

# DATA_SOURCE="local_file"
export EXCEL_FILE_PATH="GEARBOx Ontology for LLM.xlsx"
export EXCEL_SHEET_NAME="GEARBOx v6"

export RESPONSE_MODEL_OUTPUT_PATH="src/"
export OUTPUT_IC_PATH="Response_Model_IC.py"
export OUTPUT_EC_PATH="Response_Model_EC.py"
```

Run `./generate_response_model.sh` to generate both models.

## Execute GEARBOx LLM

1. Generate the response models with `./generate_response_model.sh`.
2. Put the clinical trial eligibility text files (`<NCT_ID>.txt`) in the input
   folder.
3. Run [`run_gearbox_llm.sh`](./run_gearbox_llm.sh):

```bash
./run_gearbox_llm.sh
INPUT_DATA_PATH=input_test/ N_REPEATS=1 ./run_gearbox_llm.sh   # override settings
```

The script fails early if the response models are missing and creates the
output folders. Its settings can be overridden from the environment:

| Variable | Default | Purpose |
|----------|---------|---------|
| `INPUT_DATA_PATH` | `input/` | Folder with the input `.txt` files |
| `OUTPUT_DATA_PATH` | `output/` | Folder for the final Excel summary |
| `OUTPUT_MULTIRUN_PATH` | `output/multi_run` | Folder for per-run JSON and CSV files |
| `N_REPEATS` | `3` | Number of repeated runs per input |
| `RESPONSE_MODEL_OUTPUT_PATH`, `OUTPUT_IC_PATH`, `OUTPUT_EC_PATH` | `src/`, `Response_Model_IC.py`, `Response_Model_EC.py` | Generated response models to use |

Each run writes `<id>_IC_run_<n>_<timestamp>.json`, `<id>_EC_run_<n>_<timestamp>.json`
and `summary_<id>_run_<n>_<timestamp>.csv` to `OUTPUT_MULTIRUN_PATH`. When
`N_REPEATS` is greater than 1, a majority-vote summary
`<id>_summary_output_<timestamp>.xlsx` is also written to `OUTPUT_DATA_PATH`
(see below).

### Summary spreadsheet

One workbook is written per input file, after all of its runs finish. It is
not written when `N_REPEATS` is 1. It has four sheets:

| Sheet | Contents |
|-------|----------|
| `Summary` | One row per field across the runs. Columns: `Entity`, `Most_Common_Value_IC`, `Consistency_Rate_IC`, `Most_Common_Value_EC`, `Consistency_Rate_EC`. |
| `Final_Output_IC_Run<n>` | The inclusion-criteria answers of the best IC run (run `n`). Columns: `Entity`, `Exist`, `Value`, `Facts`. |
| `Final_Output_EC_Run<n>` | The same for the exclusion criteria. IC and EC pick their best run independently, so the two `n` can differ. |
| `All_Runs` | Every run's IC and EC answers, one row per run and variable. Columns: `Run`, `Variable`, `Exist_IC`, `Value_IC`, `Exist_EC`, `Value_EC`. |

How the values are computed:

- **Majority vote.** `Summary` lists each `<variable>_exist` field and each
  `<variable>` value field. For an `_exist` field the most common answer over
  all runs wins. For a value field only the runs whose `_exist` answer matches
  the winning `_exist` answer vote, so a value from a run that said the
  variable was absent cannot win.
- **Consistency rate.** The number of runs that gave the winning answer divided
  by the total number of runs (1.0 means every run agreed). For value fields
  that count also requires the run's `_exist` answer to match the winner.
- **Best run.** Each run is scored by how many of the majority values it
  matches. The highest score wins, and the earliest run wins a tie. The best
  run is a real run, not a blend, so its sheet shows one run's raw answers.
- **Empty cells.** `Value` is empty when `Exist` is `No`. `Facts` is always
  empty (`[]`) while `answer_facts` generation is turned off in
  `src/sheet_to_model.py`.

To get the same merged IC/EC layout as `All_Runs` as CSV from the saved JSON
files, without calling the LLM again, use the post-processing script below.

## Post-process results

[`post_process.sh`](./post_process.sh) runs [`src/post_process.py`](./src/post_process.py)
(using `.venv`, then `venv`, then `python3`) to merge the inclusion and
exclusion outputs of the runs into CSV files:

```bash
# One run: merge an IC file with its matching EC file
./post_process.sh output/multi_run/NCT04915612_IC_run_1_20261117_134421.json
./post_process.sh IC.json --ec EC.json -o merged.csv

# All runs: stack every IC/EC pair in a folder into one CSV
./post_process.sh --all output/multi_run
./post_process.sh --all output/multi_run -o all_runs.csv
```

- Without `--ec`, the EC file is the IC file name with `_IC_` replaced by `_EC_`.
- Single-run output defaults to `summary_<id>_run_<n>_<timestamp>.csv` next to the
  IC file.
- `--all` writes `<folder>/aggregated_results.csv` by default, with one row per
  variable per run and added `Study`, `Run` and `Timestamp` columns. IC files
  without a matching EC file are skipped with a warning.
